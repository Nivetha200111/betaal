import 'package:material_ui/material_ui.dart';
import 'package:permission_handler/permission_handler.dart';

import 'look.dart';
import 'reminder.dart';

/// A time as this phone writes it: 8:30 PM, or 20:30.
String timeOf(BuildContext context, int hour, int minute) =>
    MaterialLocalizations.of(context).formatTimeOfDay(
      TimeOfDay(hour: hour, minute: minute),
      alwaysUse24HourFormat: MediaQuery.alwaysUse24HourFormatOf(context),
    );

/// Turns the daily knock on or off, and picks its time.
Future<void> reminderCoupon(BuildContext context, Reminder reminder) async {
  var at = TimeOfDay(hour: reminder.hour, minute: reminder.minute);
  final picked = await coupon<bool>(
    context,
    title: 'Shall I knock?',
    words: 'Once a day, to ask what happened in your book. If you’re away for two weeks, I’ll stop.',
    children: (context) => [
      StatefulBuilder(
        builder: (context, redraw) => OutlinedButton(
          style: OutlinedButton.styleFrom(
            backgroundColor: cream,
            foregroundColor: ink,
            side: const BorderSide(color: ink, width: 3),
            shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(4)),
            padding: const EdgeInsets.fromLTRB(12, 10, 12, 4),
          ),
          onPressed: () async {
            final other = await showTimePicker(context: context, initialTime: at, helpText: 'Knock at');
            if (other != null) redraw(() => at = other);
          },
          child: Text(timeOf(context, at.hour, at.minute), style: shout.copyWith(fontSize: 34)),
        ),
      ),
      const SizedBox(height: 14),
      Go(reminder.on ? 'Knock then' : 'Yes, knock', onTap: () => Navigator.pop(context, true)),
      Center(
        child: reminder.on
            ? Quiet('Stop knocking', onTap: () => Navigator.pop(context, false))
            : Quiet('No, hang quietly', onTap: () => Navigator.pop(context)),
      ),
    ],
  );
  if (picked == null) return;
  if (!picked) return reminder.stop();
  if (await reminder.knockAt(at.hour, at.minute) || !context.mounted) return;
  await settingsCoupon(
    context,
    title: 'I can’t knock!',
    words: 'Notifications are switched off for me. Turn them on in settings, then ask me again.',
  );
}

/// For something only the phone's settings can change.
Future<void> settingsCoupon(BuildContext context, {required String title, required String words}) async {
  final go = await coupon<bool>(
    context,
    title: title,
    words: words,
    children: (context) => [
      Go('Open settings', onTap: () => Navigator.pop(context, true)),
      Center(child: Quiet('Not now', onTap: () => Navigator.pop(context))),
    ],
  );
  if (go ?? false) await openAppSettings();
}
