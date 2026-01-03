# Booksetu Mobile App - Build & Publish Guide

## Overview
Your Booksetu web app has been configured with Capacitor to build native iOS and Android apps.

---

## Project Structure
```
/app/frontend/
├── android/          # Android native project
├── ios/              # iOS native project (Xcode)
├── build/            # Web build output
├── capacitor.config.json
└── package.json
```

---

## Prerequisites

### For Android (Google Play Store)
- [ ] Android Studio installed (https://developer.android.com/studio)
- [ ] Java Development Kit (JDK) 17+
- [ ] Google Play Developer Account ($25 one-time fee)
  - Sign up: https://play.google.com/console/signup

### For iOS (Apple App Store)
- [ ] Mac computer (required for iOS development)
- [ ] Xcode installed from Mac App Store
- [ ] Apple Developer Program membership ($99/year)
  - Sign up: https://developer.apple.com/programs/
- [ ] CocoaPods installed (`sudo gem install cocoapods`)

---

## Step 1: Prepare Your App

### 1.1 Update App Icons
Create app icons in these sizes and replace files:

**Android** (`android/app/src/main/res/`):
- `mipmap-hdpi/ic_launcher.png` - 72x72
- `mipmap-mdpi/ic_launcher.png` - 48x48
- `mipmap-xhdpi/ic_launcher.png` - 96x96
- `mipmap-xxhdpi/ic_launcher.png` - 144x144
- `mipmap-xxxhdpi/ic_launcher.png` - 192x192

**iOS** (`ios/App/App/Assets.xcassets/AppIcon.appiconset/`):
- Multiple sizes from 20x20 to 1024x1024
- Use a tool like https://appicon.co/ to generate all sizes

### 1.2 Update Splash Screen
Replace splash screen images:
- Android: `android/app/src/main/res/drawable/splash.png`
- iOS: `ios/App/App/Assets.xcassets/Splash.imageset/`

### 1.3 Configure App Signing

**Android:**
1. Generate a keystore:
```bash
keytool -genkey -v -keystore booksetu-release.keystore -alias booksetu -keyalg RSA -keysize 2048 -validity 10000
```
2. Store securely - you'll need this for all future updates!

**iOS:**
1. Create certificates in Apple Developer Portal
2. Create provisioning profiles for App Store distribution

---

## Step 2: Build the Apps

### 2.1 Build Web Assets
```bash
cd /app/frontend
yarn build
npx cap sync
```

### 2.2 Build Android APK/AAB

```bash
# Open in Android Studio
npx cap open android
```

In Android Studio:
1. Go to **Build > Generate Signed Bundle/APK**
2. Choose **Android App Bundle (AAB)** for Play Store
3. Select your keystore and enter credentials
4. Choose **release** build variant
5. Click **Finish**

Output: `android/app/release/app-release.aab`

### 2.3 Build iOS IPA

```bash
# Install CocoaPods dependencies (Mac only)
cd ios/App
pod install

# Open in Xcode
npx cap open ios
```

In Xcode:
1. Select **Product > Archive**
2. In Organizer, click **Distribute App**
3. Choose **App Store Connect** distribution
4. Follow the wizard to upload

---

## Step 3: Publish to Google Play Store

### 3.1 Create App Listing
1. Go to https://play.google.com/console
2. Click **Create app**
3. Fill in app details:
   - App name: **Booksetu**
   - Default language: English
   - App type: App
   - Free or Paid: Free (monetize via subscriptions)

### 3.2 Complete Store Listing
- **Short description**: Property management for room rentals
- **Full description**: Manage your rental properties, bookings, guests, and payments all in one place. Sync calendars with Airbnb, Booking.com, and more.
- **Screenshots**: Capture from app (phone & tablet)
- **Feature graphic**: 1024x500 promotional banner
- **App icon**: 512x512 high-res icon

### 3.3 Content Rating
Complete the content rating questionnaire (your app is likely "Everyone")

### 3.4 Pricing & Distribution
- Select countries for distribution
- Set app as Free

### 3.5 Upload AAB
1. Go to **Release > Production**
2. Click **Create new release**
3. Upload your `.aab` file
4. Add release notes
5. Click **Review release** then **Start rollout**

### 3.6 Review Process
- Google review takes 1-3 days for new apps
- You'll receive email notifications about status

---

## Step 4: Publish to Apple App Store

### 4.1 Create App in App Store Connect
1. Go to https://appstoreconnect.apple.com
2. Click **My Apps > + > New App**
3. Fill in:
   - Platform: iOS
   - Name: Booksetu
   - Primary language: English
   - Bundle ID: com.booksetu.app
   - SKU: BOOKSETU001

### 4.2 Complete App Information
- **Subtitle**: Property Management
- **Category**: Business
- **Privacy Policy URL**: (Required - add to your website)
- **Support URL**: Your support email/website

### 4.3 Prepare Screenshots
Required sizes:
- 6.7" iPhone (1290 x 2796)
- 6.5" iPhone (1242 x 2688)
- 5.5" iPhone (1242 x 2208)
- 12.9" iPad (2048 x 2732)

### 4.4 Upload Build
1. Archive in Xcode (Product > Archive)
2. Upload to App Store Connect
3. Wait for processing (15-30 minutes)

### 4.5 Submit for Review
1. Select your build
2. Fill in export compliance (likely "No" for encryption)
3. Answer App Review questions
4. Click **Submit for Review**

### 4.6 Review Process
- Apple review takes 1-7 days
- May require additional information or changes

---

## Step 5: Post-Launch

### Update Your App
```bash
# Make code changes
yarn build
npx cap sync

# Then rebuild in Android Studio / Xcode
```

### Version Numbers
- Update in `capacitor.config.json`
- Android: `android/app/build.gradle` (versionCode, versionName)
- iOS: In Xcode project settings

---

## Quick Commands Reference

```bash
# Build web assets
yarn build

# Sync to native projects
npx cap sync

# Open Android Studio
npx cap open android

# Open Xcode (Mac only)
npx cap open ios

# Run on Android device/emulator
npx cap run android

# Run on iOS simulator (Mac only)
npx cap run ios
```

---

## Troubleshooting

### Android Build Issues
- Ensure JDK 17+ is installed
- Run `./gradlew clean` in android folder
- Check `android/app/build.gradle` for SDK versions

### iOS Build Issues
- Run `pod install` in ios/App folder
- Clean build folder in Xcode (Cmd+Shift+K)
- Check signing & capabilities in Xcode

### Common Capacitor Issues
- Run `npx cap doctor` to diagnose
- Ensure `build` folder exists before sync
- Check `capacitor.config.json` settings

---

## App Store Optimization Tips

1. **Keywords**: property management, rental, booking, hotel, airbnb sync
2. **Screenshots**: Show key features (dashboard, calendar, bookings)
3. **Reviews**: Encourage users to leave positive reviews
4. **Updates**: Regular updates improve ranking

---

## Support
For issues with Capacitor: https://capacitorjs.com/docs
For Play Store: https://support.google.com/googleplay/android-developer
For App Store: https://developer.apple.com/support/
