import 'dart:async';
import 'dart:convert';

import 'package:file_selector/file_selector.dart';
import 'package:flutter/services.dart';
import 'package:gal/gal.dart';
import 'package:image_picker/image_picker.dart';
import 'package:material_ui/material_ui.dart';
import 'package:permission_handler/permission_handler.dart';
import 'package:share_plus/share_plus.dart';
import 'package:url_launcher/url_launcher.dart';
import 'package:webview_flutter/webview_flutter.dart';
import 'package:webview_flutter_android/webview_flutter_android.dart';

import 'look.dart';
import 'reminder.dart';
import 'reminder_coupon.dart';
import 'site.dart';

enum _Stage { opening, open, offline, broken }

/// Betaal's live pages, full screen, with the phone's own parts wired in.
class Reader extends StatefulWidget {
  const Reader({super.key, required this.reminder});
  final Reminder reminder;

  @override
  State<Reader> createState() => _ReaderState();
}

class _ReaderState extends State<Reader> with WidgetsBindingObserver {
  static const _phone = MethodChannel('betaal/phone');
  static const _patience = Duration(seconds: 25);

  final _web = WebViewController();
  late final String _bridge;
  var _stage = _Stage.opening;
  Timer? _giveUp;

  /// Where a retry should go. Keeps something shared from another app through a bad connection.
  var _going = home;

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);
    widget.reminder.plan().ignore(); // They're here, so the count starts again.
    _start();
  }

  @override
  void dispose() {
    _giveUp?.cancel();
    WidgetsBinding.instance.removeObserver(this);
    super.dispose();
  }

  Future<void> _start() async {
    _bridge = await rootBundle.loadString('assets/bridge.js');
    final android = _web.platform as AndroidWebViewController;
    await Future.wait([
      _web.setJavaScriptMode(JavaScriptMode.unrestricted),
      _web.setBackgroundColor(paper),
      _web.enableZoom(false),
      _web.setOverScrollMode(WebViewOverScrollMode.never),
      _web.addJavaScriptChannel('BetaalApp', onMessageReceived: _heard),
      _web.setNavigationDelegate(
        NavigationDelegate(
          onNavigationRequest: _navigate,
          // Safe to run more than once. The first one to reach the new page wins.
          onProgress: (_) => _connect(),
          onPageFinished: (_) => _connect(),
          onWebResourceError: (error) {
            if (error.isForMainFrame ?? false) _lose(_Stage.offline);
          },
          onHttpError: (error) {
            final uri = error.request?.uri;
            final page = isOurs(uri) && uri!.path == '/';
            if (page && (error.response?.statusCode ?? 0) >= 400) _lose(_Stage.broken);
          },
        ),
      ),
      android.setMediaPlaybackRequiresUserGesture(false),
      android.setOnPlatformPermissionRequest(_allow),
      android.setOnShowFileSelector(_chooseFile),
    ]);
    _phone.setMethodCallHandler((call) async {
      if (call.method == 'shared') await _openShared();
    });
    if (!await _openShared()) _load(home);
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    if (state != AppLifecycleState.resumed) return;
    if (_stage == _Stage.offline || _stage == _Stage.broken) _load(_going);
    widget.reminder.plan().ignore();
  }

  /* ---------- opening pages ---------- */

  void _load(Uri uri) {
    _going = uri;
    _show(_Stage.opening);
    _giveUp?.cancel();
    _giveUp = Timer(_patience, () => _lose(_Stage.offline));
    _web.loadRequest(uri);
  }

  void _lose(_Stage how) {
    _giveUp?.cancel();
    _show(how);
  }

  void _show(_Stage stage) {
    if (mounted && stage != _stage) setState(() => _stage = stage);
  }

  void _connect() => _web.runJavaScript(_bridge).ignore();

  NavigationDecision _navigate(NavigationRequest request) {
    final uri = Uri.tryParse(request.url);
    if (isOurs(uri)) return NavigationDecision.navigate;
    if (request.isMainFrame && uri != null && const ['https', 'http', 'mailto'].contains(uri.scheme)) {
      launchUrl(uri, mode: LaunchMode.externalApplication).ignore();
    }
    return NavigationDecision.prevent;
  }

  /// Opens what another app shared. False if there was nothing.
  Future<bool> _openShared() async {
    final shared = await _phone.invokeMethod<String>('takeShared');
    final uri = shared == null ? null : addressFor(shared);
    if (uri == null) return false;
    if (_stage != _Stage.open || !uri.hasFragment) {
      _load(uri);
      return true;
    }
    // In the middle of a page, the web keeps this until the reader has finished.
    await _web.runJavaScript('__betaal.open(${jsonEncode('#${uri.fragment}')})');
    return true;
  }

  /* ---------- the phone's back button ---------- */

  Future<void> _back() async {
    final went = _stage == _Stage.open ? await _ask('__betaal.back()') : 'leave';
    if (went == 'ask' && await _sureToLeave()) await _web.runJavaScript('__betaal.home()');
    if (went == 'leave') await _phone.invokeMethod('stepAside');
  }

  Future<bool> _sureToLeave() async =>
      await coupon<bool>(
        context,
        title: 'Leave this page?',
        words: 'We’re in the middle of it. If you go now, I’ll forget this bit.',
        children: (context) => [
          Go('Keep going', onTap: () => Navigator.pop(context, false)),
          Center(child: Quiet('Leave it', onTap: () => Navigator.pop(context, true))),
        ],
      ) ??
      false;

  Future<Object?> _ask(String question) async {
    final answer = await _web.runJavaScriptReturningResult(question);
    if (answer is! String) return answer;
    try {
      return jsonDecode(answer); // Android wraps answers in JSON.
    } on FormatException {
      return answer;
    }
  }

  /* ---------- what the page says ---------- */

  Future<void> _heard(JavaScriptMessage message) async {
    final said = jsonDecode(message.message);
    switch (said) {
      case {
        'kind': 'screen',
        'book': final String book,
        'pages': final int pages,
        'last': final String last,
        'step': final int step,
        'flown': final bool flown,
      }:
        _giveUp?.cancel();
        _going = home;
        if (_stage != _Stage.open) {
          _show(_Stage.open);
          _showKnock();
        }
        await widget.reminder.shelf(book: book, pages: pages, last: last, step: step, flown: flown);
      case {'kind': 'knock'}:
        await reminderCoupon(context, widget.reminder);
        _showKnock();
      case {'kind': 'share', 'id': final int id, 'image': final String image}:
        _answer(id, await _sharePanel(base64Decode(image)));
      case {'kind': 'share', 'id': final int id, 'words': final String words}:
        _answer(id, await _share(ShareParams(text: words)));
    }
  }

  void _showKnock() {
    final reminder = widget.reminder;
    final at = reminder.on ? timeOf(context, reminder.hour, reminder.minute) : '';
    _web.runJavaScript('__betaal.knock(${jsonEncode(at)})').ignore();
  }

  /// Settles the page's `navigator.share`. The problem is an error name the web knows, or null.
  void _answer(int id, String? problem) =>
      _web.runJavaScript('__betaal.shared($id, ${jsonEncode(problem)})').ignore();

  Future<String?> _share(ShareParams what) async {
    try {
      final result = await SharePlus.instance.share(what);
      return result.status == ShareResultStatus.dismissed ? 'AbortError' : null;
    } on Exception {
      return 'DataError';
    }
  }

  Future<String?> _sharePanel(Uint8List png) async {
    final send = await coupon<bool>(
      context,
      title: 'Your drawing is ready!',
      children: (context) => [
        Go('Send it to a friend', onTap: () => Navigator.pop(context, true)),
        const SizedBox(height: 6),
        Go('Save to my photos', onTap: () => Navigator.pop(context, false)),
        Center(child: Quiet('Never mind', onTap: () => Navigator.pop(context))),
      ],
    );
    if (send == null) return 'AbortError';
    if (send) {
      return _share(
        ShareParams(
          files: [XFile.fromData(png, mimeType: 'image/png')],
          fileNameOverrides: ['my-betaal.png'],
        ),
      );
    }
    try {
      if (!await Gal.hasPermission()) await Gal.requestPermission();
      await Gal.putImageBytes(png, name: 'betaal-${DateTime.now().millisecondsSinceEpoch}');
      _toast('Saved. It’s with your photos.');
      return null;
    } on GalException {
      return 'DataError';
    }
  }

  void _toast(String words) {
    if (!mounted) return;
    ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(words, textAlign: TextAlign.center)));
  }

  /* ---------- microphone, camera and files ---------- */

  Future<void> _allow(PlatformWebViewPermissionRequest request) async {
    final onlyVoice = request.types.every((type) => type == WebViewPermissionResourceType.microphone);
    if (!onlyVoice || !isOurs(Uri.tryParse(await _web.currentUrl() ?? ''))) return request.deny();
    final answer = await Permission.microphone.request();
    if (answer.isGranted) return request.grant();
    await request.deny();
    // Android won't ask again after two refusals, so the only way back is through settings.
    if (!answer.isPermanentlyDenied || !mounted) return;
    await settingsCoupon(
      context,
      title: 'I can’t hear you!',
      words: 'The microphone is switched off for me. Turn it on in settings, or type instead.',
    );
  }

  Future<List<String>> _chooseFile(FileSelectorParams wanted) async {
    try {
      final file = wanted.isCaptureEnabled ? await _photo() : await _file(wanted.acceptTypes);
      return [if (file != null) Uri.file(file.path).toString()];
    } on PlatformException {
      _toast('That didn’t open. Try again?');
      return [];
    }
  }

  Future<XFile?> _photo() async {
    final from = await coupon<ImageSource>(
      context,
      title: 'Show me the page',
      words: 'One page, held flat, with good light.',
      children: (context) => [
        Go('Take a photo', onTap: () => Navigator.pop(context, ImageSource.camera)),
        const SizedBox(height: 6),
        Go('Pick from my photos', onTap: () => Navigator.pop(context, ImageSource.gallery)),
        Center(child: Quiet('Never mind', onTap: () => Navigator.pop(context))),
      ],
    );
    if (from == null) return null;
    // The size the page would shrink it to anyway. It also turns HEIC photos into JPEG.
    return ImagePicker().pickImage(source: from, maxWidth: 2200, maxHeight: 2200, imageQuality: 88);
  }

  Future<XFile?> _file(List<String> accepted) => openFile(
    acceptedTypeGroups: [
      XTypeGroup(
        mimeTypes: [
          for (final type in accepted)
            if (type.contains('/')) type,
          if (accepted.contains('.md')) 'text/markdown',
        ],
      ),
    ],
  );

  @override
  Widget build(BuildContext context) => PopScope(
    canPop: false,
    onPopInvokedWithResult: (_, _) => _back(),
    child: AnnotatedRegion(
      value: SystemUiOverlayStyle.dark.copyWith(
        statusBarColor: Colors.transparent,
        systemNavigationBarColor: paper,
      ),
      child: Scaffold(
        backgroundColor: paper,
        body: Stack(
          fit: StackFit.expand,
          children: [
            SafeArea(child: WebViewWidget(controller: _web)),
            switch (_stage) {
              _Stage.open => const SizedBox.shrink(),
              _Stage.opening => const Night(),
              _Stage.offline => Night(
                says: 'I can’t see past this tree!',
                words: 'You seem to be offline. Your books are safe on this phone.',
                onRetry: () => _load(_going),
              ),
              _Stage.broken => Night(
                says: 'Hold on. I’m combing my beard.',
                words: 'Betaal will be back in a minute. Your books are safe on this phone.',
                onRetry: () => _load(_going),
              ),
            },
          ],
        ),
      ),
    ),
  );
}
