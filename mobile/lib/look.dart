/// The same printed-comic look as the web pages, for the few screens the app draws itself.
library;

import 'package:flutter/services.dart';
import 'package:material_ui/material_ui.dart';

const ink = Color(0xFF231A1C);
const paper = Color(0xFFF1E2BB);
const cream = Color(0xFFFFF8E6);
const note = Color(0xFFF7EDD2);
const night = Color(0xFF1A2750);
const teal = Color(0xFF1D6F78);
const gold = Color(0xFFEAB13A);
const red = Color(0xFFCF4527);
const dry = Color(0xFFA5301A);

const shout = TextStyle(fontFamily: 'Bangers', letterSpacing: 0.8, color: ink, height: 1.1);
const typed = TextStyle(fontFamily: 'Special Elite', fontSize: 16, color: ink, height: 1.4);

final look = ThemeData(
  colorScheme: ColorScheme.fromSeed(
    seedColor: red,
    primary: dry,
    surface: note,
    onSurface: ink,
    primaryContainer: gold,
    onPrimaryContainer: ink,
  ),
  fontFamily: 'Special Elite',
  scaffoldBackgroundColor: night,
  splashFactory: NoSplash.splashFactory,
  bottomSheetTheme: const BottomSheetThemeData(
    backgroundColor: Colors.transparent,
    elevation: 0,
    modalBarrierColor: Color(0x80231A1C),
  ),
  timePickerTheme: const TimePickerThemeData(
    backgroundColor: note,
    dialBackgroundColor: cream,
    hourMinuteColor: cream,
    shape: RoundedRectangleBorder(side: BorderSide(color: ink, width: 3)),
  ),
  snackBarTheme: SnackBarThemeData(
    behavior: SnackBarBehavior.floating,
    backgroundColor: gold,
    elevation: 0,
    contentTextStyle: typed,
    shape: const RoundedRectangleBorder(side: BorderSide(color: ink, width: 3.5)),
  ),
);

/// A block of red ink, with the yellow plate printed a little off.
class Go extends StatefulWidget {
  const Go(this.label, {super.key, required this.onTap});
  final String label;
  final VoidCallback onTap;

  @override
  State<Go> createState() => _GoState();
}

class _GoState extends State<Go> {
  bool _down = false;

  @override
  Widget build(BuildContext context) => Semantics(
    button: true,
    child: GestureDetector(
      onTap: widget.onTap,
      onTapDown: (_) => setState(() => _down = true),
      onTapUp: (_) => setState(() => _down = false),
      onTapCancel: () => setState(() => _down = false),
      child: Transform.translate(
        offset: _down ? const Offset(4, 4) : Offset.zero,
        child: Container(
          margin: const EdgeInsets.only(right: 7, bottom: 7),
          constraints: const BoxConstraints(minHeight: 58, minWidth: double.infinity),
          alignment: Alignment.center,
          decoration: BoxDecoration(
            color: red,
            border: Border.all(color: ink, width: 3.5),
            borderRadius: BorderRadius.circular(4),
            boxShadow: _down
                ? null
                : const [
                    BoxShadow(color: ink, offset: Offset(5, 5), spreadRadius: 1.5),
                    BoxShadow(color: gold, offset: Offset(5, 5)),
                  ],
          ),
          padding: const EdgeInsets.fromLTRB(12, 8, 12, 4),
          child: Text(
            widget.label,
            textAlign: TextAlign.center,
            style: shout.copyWith(fontSize: 27, color: const Color(0xFFFFF3D3)),
          ),
        ),
      ),
    ),
  );
}

/// The quieter choice under a button.
class Quiet extends StatelessWidget {
  const Quiet(this.label, {super.key, required this.onTap});
  final String label;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) => TextButton(
    onPressed: onTap,
    style: TextButton.styleFrom(minimumSize: const Size(48, 48), foregroundColor: ink),
    child: Text(
      label,
      style: typed.copyWith(decoration: TextDecoration.underline, decorationColor: const Color(0x77231A1C)),
    ),
  );
}

/// The coupon that slides up, as on the web pages. Resolves to what the reader picked.
Future<T?> coupon<T>(
  BuildContext context, {
  required String title,
  String? words,
  required List<Widget> Function(BuildContext) children,
}) => showModalBottomSheet<T>(
  context: context,
  isScrollControlled: true,
  useSafeArea: true,
  builder: (context) => SafeArea(
    child: Container(
      margin: const EdgeInsets.all(8),
      padding: const EdgeInsets.all(7),
      color: note,
      child: CustomPaint(
        foregroundPainter: _Dashes(),
        child: Padding(
          padding: const EdgeInsets.fromLTRB(16, 22, 16, 6),
          child: SingleChildScrollView(
            child: Column(
              mainAxisSize: MainAxisSize.min,
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                Text(title, style: shout.copyWith(fontSize: 30, color: dry)),
                if (words != null) ...[const SizedBox(height: 6), Text(words, style: typed)],
                const SizedBox(height: 14),
                ...children(context),
              ],
            ),
          ),
        ),
      ),
    ),
  ),
);

class _Dashes extends CustomPainter {
  @override
  void paint(Canvas canvas, Size size) {
    final pen = Paint()
      ..color = ink
      ..strokeWidth = 2.5
      ..style = PaintingStyle.stroke;
    final edge = Path()..addRect(Offset.zero & size);
    for (final line in edge.computeMetrics()) {
      for (var at = 0.0; at < line.length; at += 12) {
        canvas.drawPath(line.extractPath(at, at + 7), pen);
      }
    }
  }

  @override
  bool shouldRepaint(_Dashes old) => false;
}

/// Betaal and his moon, on the night the splash screen starts with: riding along at first, up his tree when he's stuck.
class Night extends StatelessWidget {
  const Night({super.key, this.says, this.words, this.onRetry});

  /// Without words this is the splash screen, carried on until his pages have loaded.
  final String? says;
  final String? words;
  final VoidCallback? onRetry;

  @override
  Widget build(BuildContext context) => AnnotatedRegion(
    value: SystemUiOverlayStyle.light.copyWith(
      statusBarColor: Colors.transparent,
      systemNavigationBarColor: night,
    ),
    child: ColoredBox(
      color: night,
      child: says == null
          ? Center(child: _picture('road', 288))
          : SafeArea(
              child: Padding(
                padding: const EdgeInsets.fromLTRB(20, 8, 13, 16),
                child: Column(
                  children: [
                    Expanded(
                      child: Center(
                        child: SingleChildScrollView(
                          child: Column(
                            children: [
                              _picture('betaal', 320),
                              Container(
                                margin: const EdgeInsets.only(right: 7),
                                padding: const EdgeInsets.fromLTRB(22, 16, 22, 12),
                                decoration: BoxDecoration(
                                  color: cream,
                                  border: Border.all(color: ink, width: 3),
                                  borderRadius: BorderRadius.circular(26),
                                ),
                                child: Text(
                                  says!,
                                  textAlign: TextAlign.center,
                                  style: shout.copyWith(fontSize: 25),
                                ),
                              ),
                              const SizedBox(height: 16),
                              Text(
                                words ?? '',
                                textAlign: TextAlign.center,
                                style: typed.copyWith(color: paper),
                              ),
                            ],
                          ),
                        ),
                      ),
                    ),
                    const SizedBox(height: 16),
                    Go('Try again', onTap: onRetry ?? () {}),
                  ],
                ),
              ),
            ),
    ),
  );

  Widget _picture(String name, double size) =>
      Image.asset('assets/$name.png', width: size, height: size, excludeFromSemantics: true);
}
