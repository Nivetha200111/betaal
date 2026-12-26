import 'package:material_ui/material_ui.dart';

import 'look.dart';
import 'reader.dart';
import 'reminder.dart';

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  final reminder = await Reminder.load();
  runApp(
    MaterialApp(
      title: 'Betaal',
      debugShowCheckedModeBanner: false,
      theme: look,
      home: Reader(reminder: reminder),
    ),
  );
}
