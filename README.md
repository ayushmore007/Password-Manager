# 🛡️ Premium Cyber-Security Password Manager

A modern, high-security desktop Password Manager built with **Python**, **Tkinter (ttkbootstrap)**, and **Twilio API Integration**. Featuring multi-factor OTP verification, a high-entropy password generator, a cyber-strength analytics algorithm, and a secure local notepad-style manager interface.

---

## ✨ Features

### 🔐 1. Dual-Mode Multi-Factor Authentication (MFA)
*   **Twilio SMS Integration:** Real-time 6-digit OTP delivery directly to your mobile phone.
*   **Built-in SMS Simulator:** Seamless fallback mode! If Twilio is not configured or dependencies are missing, a simulated SMS dialog pops up on your screen, allowing local testing and execution out-of-the-box.

### 📊 2. Cyber-Strength Analytics Engine
*   **Live Score Rating:** Real-time character entropy analysis scoring passwords from `0` to `100`.
*   **Rule-Based Checks:** Evaluates password length, character casing, numerical inclusion, and special symbols.
*   **Repeating Character Penalty:** Actively penalizes low-entropy patterns like consecutive duplicate characters (e.g., `aa`, `11`).
*   **Strict Security Policy:** Blocks saving any password with a security score of `80` or below, enforcing elite password hygiene.

### 🎲 3. Ultra-Secure Password Generator
*   **16-Character High-Entropy:** Creates robust combinations mixing uppercase, lowercase, numbers, and rare symbols (`"';|+-`).
*   **Zero-Consecutive Duplicates:** Enforces a customized shuffle algorithm ensuring no back-to-back duplicate characters are ever generated.

### 📝 4. Notepad-Style Manager Dashboard
*   **Cyborg Dark UI:** Beautiful, cyber-themed interface powered by modern glassmorphism styling and flat digital accents.
*   **Live Sidebar & Search:** Instantly list and filter your saved platforms and organizations using a real-time keypress filter.
*   **Full CRUD Support:** Easily view (with toggle hide/show), copy-to-clipboard, edit, and delete entries.
*   **Safe Local Persistence:** Securely stores encrypted/plaintext structures inside a clean local `passwords.json` database.

---

## 🛠️ Tech Stack & Requirements

*   **Language:** Python 3.8+
*   **GUI Framework:** Tkinter with `ttkbootstrap` (Cyborg theme)
*   **MFA Gateway:** Twilio REST API
*   **Libraries:** `pyperclip`, `python-dotenv`, `twilio`

---

## 🚀 Installation & Setup

### 1. Clone the Project
```bash
git clone https://github.com/ayushmore007/Password-Manager.git
cd Password-Manager
```

### 2. Install Dependencies
Install all required libraries using `pip`:
```bash
pip install twilio python-dotenv ttkbootstrap pyperclip
```

### 3. Configure Credentials (Optional but Recommended)
To enable real SMS delivery, create a file named `.env` in the root directory:

```env
TWILIO_ACCOUNT_SID=your_actual_account_sid_here
TWILIO_AUTH_TOKEN=your_actual_auth_token_here
TWILIO_PHONE_NUMBER=your_twilio_virtual_phone_number_here
```
> ⚠️ **Security Warning:** The `.env` file containing these sensitive credentials, along with `passwords.json`, is automatically excluded from git tracking via the project's pre-configured `.gitignore`. **Never share these files publicly!**

---

## 🖥️ How to Run

Execute the main application file:
```bash
python CP1.py
```

### Quick Walkthrough:
1.  **Authentication:** Enter your phone number (e.g., `+1234567890`).
    *   *If configured:* A real SMS code will be sent to your phone via Twilio.
    *   *If not configured:* The app automatically alerts you and pops up the **SMS Simulator** with your 6-digit code.
2.  **Verify:** Copy the code into the OTP entry field and hit **Verify & Login**.
3.  **Manage:** Create new platforms, generate ultra-secure 16-character passwords, copy them to the clipboard, and save them. 

---

## 🛡️ Security Design Guidelines

*   **No Placeholders:** Built with production-ready logical flows.
*   **Double Protection:** Heavy use of standard `.gitignore` rules shielding your sensitive environment settings (`.env`) and database storage (`passwords.json`).
*   **Robust Fail-Safe:** Prevents application crashes if optional modules like Twilio are missing by falling back gracefully to simulator modules.

---

*Developed by Antigravity under Gemini pair-programming.*
