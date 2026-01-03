# Booksetu Android App - Complete Build Guide

## 🚨 Important Note
Building Android APKs requires Android Studio on a desktop computer (Windows, Mac, or Linux x86).
The cloud environment cannot build APKs due to architecture limitations.

---

## Step 1: Download the Project

### Option A: From Emergent Platform
1. Click **"Save to GitHub"** button in the chat
2. Clone your repository to your computer:
   ```bash
   git clone https://github.com/YOUR_USERNAME/YOUR_REPO.git
   cd YOUR_REPO/frontend
   ```

### Option B: Download ZIP
1. In Emergent, go to the **Files** panel
2. Navigate to `/app/frontend/`
3. Download `android-project.zip`
4. Extract to your computer

---

## Step 2: Install Required Software

### 2.1 Install Android Studio
1. Go to: https://developer.android.com/studio
2. Download for your OS (Windows/Mac/Linux)
3. Run the installer
4. During setup, ensure these are checked:
   - Android SDK
   - Android SDK Platform
   - Android Virtual Device (AVD)

### 2.2 First-time Android Studio Setup
1. Open Android Studio
2. Go to **Tools > SDK Manager**
3. Install:
   - **SDK Platforms**: Android 14 (API 34)
   - **SDK Tools**: Android SDK Build-Tools 34

---

## Step 3: Open the Project

1. Open Android Studio
2. Select **"Open an Existing Project"**
3. Navigate to the `android` folder inside your frontend directory
4. Click **OK**
5. Wait for Gradle sync to complete (may take 5-10 minutes first time)

If Gradle sync fails:
- Click **File > Sync Project with Gradle Files**
- Or click the "Sync" icon in the toolbar

---

## Step 4: Test on Emulator (Optional)

1. Go to **Tools > Device Manager**
2. Click **"Create Device"**
3. Select a phone (e.g., Pixel 7)
4. Select **Android 14 (API 34)** system image
5. Click **Finish**
6. Click the **Play** button to run the app

---

## Step 5: Build Debug APK (For Testing)

1. Go to **Build > Build Bundle(s) / APK(s) > Build APK(s)**
2. Wait for build to complete
3. Click **"locate"** in the notification
4. APK location: `android/app/build/outputs/apk/debug/app-debug.apk`

You can install this on your Android phone for testing!

---

## Step 6: Build Release APK/AAB (For Play Store)

### 6.1 Create a Signing Key (First Time Only)

1. Go to **Build > Generate Signed Bundle / APK**
2. Select **Android App Bundle** (recommended for Play Store)
3. Click **Create new...**
4. Fill in:
   - **Key store path**: Choose location (e.g., `booksetu-release.keystore`)
   - **Password**: Create a strong password
   - **Alias**: `booksetu`
   - **Validity**: 25 years
   - **Certificate**: Fill in your organization details
5. Click **OK**

⚠️ **IMPORTANT**: Save this keystore file and passwords securely! You need them for all future updates.

### 6.2 Build the Release

1. Go to **Build > Generate Signed Bundle / APK**
2. Select **Android App Bundle** (AAB) for Play Store
3. Choose your keystore and enter passwords
4. Select **release** build variant
5. Click **Finish**
6. Output: `android/app/release/app-release.aab`

---

## Step 7: Publish to Google Play Store

### 7.1 Create Developer Account
1. Go to: https://play.google.com/console
2. Pay $25 one-time registration fee
3. Complete identity verification (takes 24-48 hours)

### 7.2 Create Your App
1. Click **"Create app"**
2. Fill in:
   - **App name**: Booksetu
   - **Default language**: English (US)
   - **App or game**: App
   - **Free or paid**: Free

### 7.3 Set Up Store Listing
Navigate through each section:

**1. App information**
- App name: Booksetu
- Short description: Property management for rentals
- Full description: (See below)

**2. Graphics**
- App icon: 512x512 PNG
- Feature graphic: 1024x500 PNG
- Screenshots: At least 2 phone screenshots

**3. Categorization**
- Category: Business
- Tags: property management, rental, booking

### 7.4 Upload Your App
1. Go to **Release > Production**
2. Click **"Create new release"**
3. Upload your `.aab` file
4. Add release notes: "Initial release of Booksetu - Property Management App"
5. Click **"Review release"**
6. Click **"Start rollout to Production"**

### 7.5 Complete Required Sections
Before publishing, complete:
- ✅ Privacy policy URL
- ✅ App content rating questionnaire
- ✅ Target audience and content
- ✅ Data safety form

---

## App Description (Copy & Paste)

**Short Description (80 chars max):**
```
Property management made easy. Track bookings, guests, and revenue in one app.
```

**Full Description:**
```
Booksetu is the complete property management solution for homestay and rental property owners.

✨ KEY FEATURES:

📅 Booking Management
• Create and manage guest bookings
• Visual booking calendar
• Automatic availability tracking

🏠 Property & Room Management
• Manage multiple properties
• Add rooms with details, rates, and amenities
• Set seasonal and special rates

👥 Guest Management
• Store guest information securely
• Track booking history
• Send confirmations via WhatsApp

💰 Revenue Tracking
• Dashboard with revenue insights
• Generate professional invoices
• GST/tax support for Indian businesses

🔄 OTA Calendar Sync
• Sync with Airbnb, Booking.com, VRBO
• Import external calendars
• Prevent double bookings

👨‍💼 Team Management (Pro)
• Add team members
• Manage multiple properties
• Role-based access

📱 Works Everywhere
• Web app for desktop
• Mobile app for on-the-go management
• Real-time sync across devices

Start with a 6-month FREE trial. No credit card required.

Perfect for:
• Homestay owners
• Vacation rental managers
• Guest house operators
• Small hotel owners

Download now and simplify your property management!
```

---

## Troubleshooting

### Gradle Sync Failed
- Go to **File > Invalidate Caches and Restart**
- Delete `android/.gradle` folder and re-sync

### Build Failed
- Check **Build > Build Output** for error details
- Ensure Android SDK 34 is installed
- Try **Build > Clean Project** then rebuild

### App Crashes on Device
- Check **Logcat** in Android Studio for errors
- Ensure your device has Android 7.0 or higher

---

## Need Help?

- Android Studio Guide: https://developer.android.com/studio/intro
- Play Console Help: https://support.google.com/googleplay/android-developer
- Capacitor Docs: https://capacitorjs.com/docs/android

---

## Quick Reference

| Item | Location/Value |
|------|----------------|
| Package Name | com.booksetu.app |
| Min SDK | Android 5.1 (API 22) |
| Target SDK | Android 14 (API 34) |
| AAB Output | `android/app/release/app-release.aab` |
| APK Output | `android/app/build/outputs/apk/debug/app-debug.apk` |
