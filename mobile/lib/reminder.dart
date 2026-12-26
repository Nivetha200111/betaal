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

  /// What's on the reader's shelf now: the book they're reading, if any, and how many pages they've told.
  Future<void> shelf(String book, int pages) async {
    final before = _saved.getInt('pages');
    if (before == pages && _saved.getString('book') == book) return;
    if (before != null && pages > before) {
      await _saved.setString('told', _today());
    }
    await _saved.setInt('pages', pages);
    await _saved.setString('book', book);
    await plan();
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
      toldToday: _saved.getString('told') == _today(),
    );
    for (final (i, knock) in next.indexed) {
      await _plugin.zonedSchedule(
        id: i,
        title: 'Knock, knock!',
        body: knock.says,
        scheduledDate: tz.TZDateTime.from(knock.at, tz.UTC),
        // A few minutes either way is fine, and needs no special permission.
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
