import 'package:betaal/look.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';

void main() {
  testWidgets('the offline screen fits a small phone with large text, and offers another try', (
    tester,
  ) async {
    tester.view.physicalSize = const Size(320, 560);
    tester.view.devicePixelRatio = 1;
    tester.platformDispatcher.textScaleFactorTestValue = 1.6;
    addTearDown(tester.view.reset);
    addTearDown(tester.platformDispatcher.clearTextScaleFactorTestValue);
    var tries = 0;
    await tester.pumpWidget(
      MaterialApp(
        theme: look,
        home: Scaffold(
          body: Night(
            says: 'I can’t see past this tree!',
            words: 'You seem to be offline.',
            onRetry: () => tries++,
          ),
        ),
      ),
    );
    await tester.tap(find.text('Try again'));
    expect(tries, 1);
    expect(tester.takeException(), isNull);
  });

  testWidgets('a coupon gives back what was picked, and nothing if it is closed', (tester) async {
    final picked = <bool?>[];
    await tester.pumpWidget(
      MaterialApp(
        theme: look,
        home: Builder(
          builder: (context) => TextButton(
            onPressed: () async => picked.add(
              await coupon<bool>(
                context,
                title: 'Leave this page?',
                children: (context) => [Go('Leave', onTap: () => Navigator.pop(context, true))],
              ),
            ),
            child: const Text('open'),
          ),
        ),
      ),
    );
    await tester.tap(find.text('open'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Leave'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('open'));
    await tester.pumpAndSettle();
    await tester.tapAt(const Offset(5, 5));
    await tester.pumpAndSettle();
    expect(picked, [true, null]);
  });
}
