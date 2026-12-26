# Betaal for Android

The live [Betaal](https://betaal-production.up.railway.app) pages, full screen, plus what a website can't do well:

- **Share to Betaal.** Share a link or some text from any app, and Betaal opens it ready to read.
- **A daily knock.** Betaal asks what happened next in the book you're reading, at a time you pick, or up to an hour later if Android is saving battery. On the second day without a page he warns you he's flying back to his tree. It's off until you turn it on, at the foot of **My day**, and stops if you're away for two weeks.
- **Your phone's own camera, photos, files, microphone and share sheet**, and a way to save a panel or a diagram to your photos.

There are no keys or accounts in the app. It only talks to the live site.

## Set up

You need [Flutter](https://docs.flutter.dev/get-started/install) 3.50 or newer, and the Android SDK with its licences accepted. `flutter doctor` says what's missing.

```bash
cd mobile
flutter pub get
flutter run
```

## Build an APK

```bash
flutter build apk --release --target-platform android-arm64
```

It lands in `build/app/outputs/flutter-apk/app-release.apk`. It's signed with this computer's debug key, which is fine for trying it on your own phone. A Play Store release needs its own key, kept out of git.

To put it on a phone, turn on USB debugging, plug the phone in, and run:

```bash
adb install -r build/app/outputs/flutter-apk/app-release.apk
```

Or send yourself the file and open it on the phone. Android asks once to allow installing from that app.

## Test

```bash
flutter analyze
```

```bash
flutter test
```

To try it without spending Sarvam credits, run the web app without a key from the repo's main folder. It answers in demo mode.

```bash
SARVAM_API_KEY= DATA_DIR=/tmp/betaal-demo uv run uvicorn --factory app.main:create_app --port 8123
```

Then, from `mobile`, point a debug build at it. The phone or emulator reaches it through `adb reverse`, and `localhost` counts as secure, so the microphone works.

```bash
adb reverse tcp:8123 tcp:8123
```

```bash
flutter run --dart-define=SITE=http://localhost:8123
```

## Where things are

| File | |
|---|---|
| `lib/reader.dart` | The web view, and everything wired into it |
| `lib/site.dart` | The site's address, and turning shared text into one to open |
| `assets/bridge.js` | Runs in the page: sharing, the back button, the "Remind me" line |
| `lib/knocks.dart` | What Betaal says when he knocks, and when |
| `lib/reminder.dart` | Plans the knocks as notifications on the phone |
| `lib/look.dart` | The comic look, for the few screens the app draws |
| `android/.../MainActivity.kt` | Receives what other apps share |
| `art/make.sh` | Redraws the icon, splash screen and pictures from `art/icon.html` |

`bridge.js` finds things on the page by their ids and classes: `#app > .s`, `.home`, `.sheet button.link` and `#today > .side`. It also reads the reader's books and the night road (`road: {step, last, away}`) from `localStorage`. If any of those change in `app/static/app.js`, change them here too. `lib/knocks.dart` has its own copy of `PATIENCE`, the days before he flies home.

`art/carried.webp` and `art/hang.webp` are copies of the site's paintings in `app/static/betaal`. Copy them again and run `art/make.sh` if they change.

## Fonts

[Bangers](https://fonts.google.com/specimen/Bangers) (SIL Open Font License) and [Special Elite](https://fonts.google.com/specimen/Special+Elite) (Apache License 2.0). Their licences are in `assets/fonts`.
