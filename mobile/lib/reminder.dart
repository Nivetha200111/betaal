import 'dart:ui' show Color;

import 'package:flutter_local_notifications/flutter_local_notifications.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:timezone/timezone.dart' as tz;

import 'knocks.dart';

/// The daily knock. Off until the reader turns it on, and planned entirely on their phone.
class Reminder {
  Reminder._(this._saved) : _planned = _saved.getBool('on') ?? false;

  static Future<Reminder> load() async {
    final saved = await SharedPreferencesWithCache.create(
      cacheOptions: const SharedPreferencesWithCacheOptions(),
    );
    return Reminder._(saved);
  }

  static final _plugin = FlutterLocalNotificationsPlugin();
  final SharedPreferencesWithCache _saved;
  Future<void> _planning = Future.value();

  /// Whether there may be knocks waiting that need clearing.
  bool _planned;

  /// Only set up once a knock is wanted, so nothing here can keep the app from opening.
  late final _ready = _plugin.initialize(
    settings: const InitializationSettings(android: AndroidInitializationSettings('ic_knock')),
  );

  bool get on => _saved.getBool('on') ?? false;
  int get hour => _saved.getInt('hour') ?? 20;
  int get minute => _saved.getInt('minute') ?? 30;

  /// Turns the knock on at this time. False if Android won't allow notifications.
  Future<bool> knockAt(int hour, int minute) async {
    await _ready;
    final android = _plugin.resolvePlatformSpecificImplementation<AndroidFlutterLocalNotificationsPlugin>();
    if (await android?.requestNotificationsPermission() == false) return false;
    await _saved.setInt('hour', hour);
    await _saved.setInt('minute', minute);
    await _saved.setBool('on', true);
    await plan();
    return true;
  }

  Future<void> stop() async {
    await _saved.setBool('on', false);
    await plan();
  }

  /// What the page remembers now: the book they're reading, if any, how many pages they've told, and the night road.
  ///
  /// [last] is the day they last told him something, or empty before they set out.
  Future<void> shelf({
    required String book,
    required int pages,
    required String last,
    required int step,
    required bool flown,
  }) async {
    final next = {'book': book, 'pages': pages, 'last': last, 'step': step, 'flown': flown};
    if (next.entries.every((now) => _saved.get(now.key) == now.value)) return;
    final before = _saved.getInt('pages');
    final setOut = _saved.getString('last') ?? '';
    final walked = setOut.isNotEmpty && last == _today() && (last != setOut || step != _saved.getInt('step'));
    if (walked || (before != null && pages > before)) await _saved.setString('told', _today());
    await _saved.setString('book', book);
    await _saved.setInt('pages', pages);
    await _saved.setString('last', last);
    await _saved.setInt('step', step);
    await _saved.setBool('flown', flown);
    await plan();
  }

  Road? get _road {
    final last = DateTime.tryParse(_saved.getString('last') ?? '');
    if (last == null) return null;
    return Road(last: last, riding: (_saved.getInt('step') ?? 0) > 0 && !(_saved.getBool('flown') ?? false));
  }

  /// Plans the next two weeks again. Runs one at a time, so two plans never mix.
  Future<void> plan() => _planning = _planning.then((_) => _plan(), onError: (_) => _plan());

  Future<void> _plan() async {
    if (!on && !_planned) return;
    await _ready;
    await _plugin.cancelAllPendingNotifications();
    _planned = on;
    if (!on) return;
    final next = knocks(
      now: DateTime.now(),
      hour: hour,
      minute: minute,
      book: _saved.getString('book'),
      road: _road,
      toldToday: _saved.getString('told') == _today(),
    );
    for (final (i, knock) in next.indexed) {
      await _plugin.zonedSchedule(
        id: i,
        title: 'Knock, knock!',
        body: knock.says,
        scheduledDate: tz.TZDateTime.from(knock.at, tz.UTC),
        // Android may wait up to an hour, to save battery. On the dot would need a special permission.
        androidScheduleMode: AndroidScheduleMode.inexactAllowWhileIdle,
        notificationDetails: NotificationDetails(
          android: AndroidNotificationDetails(
            'knock',
            'Daily knock',
            channelDescription: 'Betaal asks what happened in your book.',
            styleInformation: BigTextStyleInformation(knock.says),
            color: const Color(0xFFCF4527),
            // Gone before the next one, so knocks never pile up.
            timeoutAfter: const Duration(hours: 20).inMilliseconds,
          ),
        ),
      );
    }
  }

  static String _today() => DateTime.now().toIso8601String().substring(0, 10);
}
