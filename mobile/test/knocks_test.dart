import 'package:betaal/knocks.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  final evening = DateTime(2026, 12, 26, 18);
  const book = 'Crime and Punishment';

  test('knocks once a day for two weeks, at the time they picked', () {
    final all = knocks(now: evening, hour: 20, minute: 30);
    expect(all, hasLength(14));
    for (final (i, knock) in all.indexed) {
      expect(knock.at, DateTime(2026, 12, 26 + i, 20, 30));
    }
    expect(all.last.says, contains('stop knocking'));
  });

  test('starts tomorrow if the time has passed, or they have told a page today', () {
    final tomorrow = DateTime(2026, 12, 27);
    expect(knocks(now: evening, hour: 9, minute: 0).first.at, tomorrow.add(const Duration(hours: 9)));
    expect(
      knocks(now: evening, hour: 20, minute: 0, toldToday: true).first.at,
      tomorrow.add(const Duration(hours: 20)),
    );
  });

  test('names their book, and counts the days it has waited', () {
    final all = knocks(now: evening, hour: 20, minute: 30, book: book);
    expect(all.take(13).every((knock) => knock.says.contains('“$book”')), isTrue);
    expect(all[2].says, contains('for two days'));
    expect(all[12].says, contains('for twelve days'));
    for (var i = 1; i < all.length; i++) {
      expect(all[i].says, isNot(all[i - 1].says));
    }
  });

  test('never names a book when there is none on the go', () {
    for (final none in [null, '']) {
      final all = knocks(now: evening, hour: 20, minute: 30, book: none);
      expect(all.any((knock) => knock.says.contains('“') || knock.says.contains('{')), isFalse);
    }
  });
}
