import tkinter as tk
# pyrefly: ignore [missing-import]
import ttkbootstrap as tb
from ttkbootstrap.constants import *
from tkinter import messagebox
import re
import random
import string
import pyperclip
import json
import os

# Safe imports for Twilio and dotenv to prevent app crashes on missing packages
try:
    from dotenv import load_dotenv
    HAS_DOTENV = True
except ImportError:
    HAS_DOTENV = False

try:
    from twilio.rest import Client
    HAS_TWILIO = True
except ImportError:
    HAS_TWILIO = False

# Load environment variables if available
if HAS_DOTENV:
    load_dotenv()

TWILIO_SID = os.getenv("TWILIO_ACCOUNT_SID")
TWILIO_TOKEN = os.getenv("TWILIO_AUTH_TOKEN")
TWILIO_NUMBER = os.getenv("TWILIO_PHONE_NUMBER")

# Trim whitespace from the credentials if they exist to prevent auth failures
if TWILIO_SID:
    TWILIO_SID = TWILIO_SID.strip()
if TWILIO_TOKEN:
    TWILIO_TOKEN = TWILIO_TOKEN.strip()
if TWILIO_NUMBER:
    TWILIO_NUMBER = TWILIO_NUMBER.strip()

# --- PERSISTENCE ---
PASSWORDS_FILE = "passwords.json"

def load_passwords():
    if os.path.exists(PASSWORDS_FILE):
        try:
            with open(PASSWORDS_FILE, "r") as f:
                return json.load(f)
        except Exception:
            return {}
    return {}

def save_passwords(data):
    try:
        with open(PASSWORDS_FILE, "w") as f:
            json.dump(data, f, indent=4)
    except Exception as e:
        messagebox.showerror("Error", f"Could not save passwords: {e}")

# Load active dictionary
saved_passwords = load_passwords()
selected_org = None  # Tracks currently selected organization (None = New)
current_otp = None  # Tracks active OTP

# --- CYBER STRENGTH ALGORITHM ---
def check_password_strength(password):
    score = 0
    suggestions = []

    # 1. Length Check
    if len(password) >= 8:
        score += 20
    else:
        suggestions.append("Use at least 8 characters")

    # 2. Uppercase Check
    if any(char.isupper() for char in password):
        score += 20
    else:
        suggestions.append("Add uppercase letters")

    # 3. Lowercase Check
    if any(char.islower() for char in password):
        score += 20
    else:
        suggestions.append("Add lowercase letters")

    # 4. Numbers Check
    if any(char.isdigit() for char in password):
        score += 20


    else:
        suggestions.append("Add numbers")

    # 5. Special Character Check (Standard Specials)
    if re.search(r'[!@#$%^&*()_+=<>?/{}~|]', password) or any(c in "\"\';|+-" for c in password):
        score += 20
    else:
        suggestions.append("Add special characters")

    # 6. Consecutive Duplicate Check (Requested Rule)
    has_consecutive = False
    for i in range(len(password) - 1):
        if password[i] == password[i+1]:
            has_consecutive = True
            break
    if has_consecutive:
        # Security Penalty: Repeating characters lower entropy and are easily cracked
        score = max(0, score - 20)
        suggestions.append("Avoid consecutive repeating characters (e.g. 'aa')")

    return score, suggestions

# --- INITIALIZE MAIN WINDOW ---
root = tb.Window(themename="cyborg")
root.title("PASSWORD MANAGER & STRENGTH CHECKER")
root.geometry("950x700")
root.resizable(False, False)

# Main Container Frame
container = tb.Frame(root)
container.pack(fill=BOTH, expand=True)

# --- OTP SMS SIMULATOR DIALOG ---
def show_sms_simulator(phone_number, otp_code):
    sim = tk.Toplevel(root)
    sim.title("SMS Simulator")
    sim.geometry("340x240")
    sim.resizable(False, False)
    sim.attributes("-topmost", True)
    sim.configure(bg="#1A1A1A")
    
    # Header
    title_bar = tb.Label(
        sim, 
        text="💬 MESSAGE RECEIVED", 
        font=("Consolas", 12, "bold"), 
        foreground="cyan", 
        background="#1A1A1A"
    )
    title_bar.pack(pady=12)
    
    # Phone header
    sender_lbl = tb.Label(
        sim, 
        text=f"From: OTP-GATEWAY\nTo: {phone_number}", 
        font=("Consolas", 9), 
        foreground="gray", 
        background="#1A1A1A"
    )
    sender_lbl.pack(pady=5)
    
    # Outer container for bubble effect
    bubble_frame = tb.Frame(sim)
    bubble_frame.pack(padx=20, pady=10, fill=BOTH, expand=True)
    
    sms_text = tb.Label(
        bubble_frame,
        text=f"Your Password Manager verification code is:\n\n{otp_code}\n\nDo not share this code.",
        font=("Consolas", 10, "bold"),
        wraplength=280,
        justify="center",
        foreground="#39ff14",
        background="#111111",
        padding=15
    )
    sms_text.pack(fill=BOTH, expand=True)

# --- LOGIN SCREEN CONTROLLERS ---
def handle_send_otp():
    global current_otp
    phone = phone_entry.get().strip()
    
    # Remove non-digits for parsing (except +)
    clean_phone = re.sub(r'[^\d+]', '', phone)
    
    # Simple validation
    if not clean_phone or len(clean_phone) < 10:
        messagebox.showerror("Invalid Input", "Please enter a valid phone number (minimum 10 digits).")
        return
    
    # Generate 6-digit random OTP
    current_otp = "".join(random.choices(string.digits, k=6))
    
    # We check if Twilio is actually configured in the environment
    twilio_is_configured = bool(HAS_TWILIO and HAS_DOTENV and TWILIO_SID and TWILIO_TOKEN and TWILIO_NUMBER)
    
    if not twilio_is_configured:
        # If Twilio is NOT configured at all, fall back to the Simulator popup
        if not HAS_TWILIO or not HAS_DOTENV:
            error_msg = "Python packages 'twilio' and/or 'python-dotenv' are not installed.\n\nPlease run:\npip install twilio python-dotenv"
        else:
            error_msg = "Twilio credentials are not fully configured in your .env file.\n\nPlease fill in TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN, and TWILIO_PHONE_NUMBER."
            
        # Enable inputs for local simulator testing
        otp_entry.config(state=NORMAL)
        verify_btn.config(state=NORMAL)
        otp_entry.focus()
        
        # Display the simulated SMS popup as fallback
        show_sms_simulator(phone, current_otp)
        warning_text = f"Notice: Falling back to simulator.\n\nReason:\n{error_msg}"
        messagebox.showwarning("Using OTP Simulator", warning_text)
        
    else:
        # Twilio IS configured. We must send a real SMS and NOT fall back to simulator if it fails!
        twilio_recipient = clean_phone
        if not twilio_recipient.startswith("+"):
            if len(twilio_recipient) == 10:
                twilio_recipient = "+91" + twilio_recipient  # Default to India country code based on GMT+5:30 local time
            else:
                twilio_recipient = "+" + twilio_recipient
                
        try:
            # Enable inputs first so they can enter OTP once sent
            otp_entry.config(state=NORMAL)
            verify_btn.config(state=NORMAL)
            otp_entry.focus()
            
            client = Client(TWILIO_SID, TWILIO_TOKEN)
            message = client.messages.create(
                body=f"Your Password Manager verification code is: {current_otp}. Do not share this code.",
                from_=TWILIO_NUMBER,
                to=twilio_recipient
            )
            messagebox.showinfo("OTP Sent", f"A genuine OTP verification code has been sent to {twilio_recipient} via Twilio.")
            
        except Exception as e:
            # Twilio failed! Reset OTP state, clear input, disable controls so they cannot bypass login
            current_otp = None
            otp_entry.delete(0, tk.END)
            otp_entry.config(state=DISABLED)
            verify_btn.config(state=DISABLED)
            
            # Format clean user-friendly message for common Twilio trial limits
            err_str = str(e)
            if "is not a mobile number" in err_str or "unverified" in err_str.lower() or "not verified" in err_str.lower():
                messagebox.showerror(
                    "Twilio Delivery Error", 
                    f"SMS sending failed. The number '{twilio_recipient}' is not verified on your Twilio Trial account.\n\nPlease add and verify this number in your Twilio Console before trying again."
                )
            else:
                messagebox.showerror("Twilio Delivery Error", f"Failed to send SMS via Twilio:\n\n{err_str}")

def handle_verify_login():
    entered_otp = otp_entry.get().strip()
    if not current_otp:
        messagebox.showerror("Error", "Please send an OTP first.")
        return
        
    if entered_otp == current_otp:
        messagebox.showinfo("Login Success", "Access Granted to Password Terminal.")
        show_manager_frame()
    else:
        messagebox.showerror("Access Denied", "Incorrect OTP code. Please try again.")

# --- MAIN MANAGER SCREEN CONTROLLERS ---
def load_sidebar_items(filter_query=""):
    platform_listbox.delete(0, tk.END)
    for org in sorted(saved_passwords.keys()):
        if filter_query == "" or filter_query.lower() in org.lower():
            platform_listbox.insert(tk.END, org)

def on_search_key(event):
    query = search_entry.get()
    load_sidebar_items(query)

def on_select_org(event):
    global selected_org
    if not platform_listbox.curselection():
        return
    
    index = int(platform_listbox.curselection()[0])
    selected_org = platform_listbox.get(index)
    
    # Load into editor form
    org_entry.delete(0, tk.END)
    org_entry.insert(0, selected_org)
    
    pwd_entry.delete(0, tk.END)
    pwd_entry.insert(0, saved_passwords[selected_org])
    
    # Enable widgets & update analytics
    show_active_editor()
    delete_btn.config(state=NORMAL)
    analyze_password()

def show_active_editor():
    placeholder_frame.pack_forget()
    editor_form_frame.pack(fill=BOTH, expand=True, padx=25, pady=20)

def show_empty_placeholder():
    editor_form_frame.pack_forget()
    placeholder_frame.pack(fill=BOTH, expand=True)

def handle_new_password():
    global selected_org
    selected_org = None
    
    # Reset editor UI
    org_entry.delete(0, tk.END)
    pwd_entry.delete(0, tk.END)
    
    # Remove selections in list
    platform_listbox.selection_clear(0, tk.END)
    
    # Disable delete button
    delete_btn.config(state=DISABLED)
    
    # Open form
    show_active_editor()
    org_entry.focus()
    analyze_password()

def handle_save_password():
    global selected_org
    org_name = org_entry.get().strip()
    password = pwd_entry.get().strip()
    
    if not org_name:
        messagebox.showwarning("Save Error", "Please specify the platform / organization name.")
        org_entry.focus()
        return
        
    if not password:
        messagebox.showwarning("Save Error", "Please provide a password.")
        pwd_entry.focus()
        return
        
    # Security Policy: Only allow saving STRONG passwords (score > 80)
    score, _ = check_password_strength(password)
    if score <= 80:
        messagebox.showerror(
            "Security Policy Violation",
            "For your safety, the system only allows saving STRONG passwords.\n\nPlease fix the security suggestions to make your password stronger before saving."
        )
        pwd_entry.focus()
        return
        
    # Save to dictionary and JSON
    saved_passwords[org_name] = password
    save_passwords(saved_passwords)
    
    selected_org = org_name
    
    # Refresh sidebar and highlight new selection
    load_sidebar_items(search_entry.get())
    
    # Select the saved item in listbox
    for idx in range(platform_listbox.size()):
        if platform_listbox.get(idx) == org_name:
            platform_listbox.selection_clear(0, tk.END)
            platform_listbox.selection_set(idx)
            platform_listbox.see(idx)
            break
            
    # Enable delete
    delete_btn.config(state=NORMAL)
    
    # Cool short status banner
    status_label.config(text="✓ Password Saved Successfully!", foreground="#39ff14")
    root.after(3000, lambda: status_label.config(text=""))

def handle_delete_password():
    global selected_org
    if not selected_org or selected_org not in saved_passwords:
        return
        
    confirm = messagebox.askyesno("Confirm Delete", f"Are you sure you want to delete the password for '{selected_org}'?")
    if confirm:
        # Delete from dict & save
        del saved_passwords[selected_org]
        save_passwords(saved_passwords)
        
        # Reset selection
        selected_org = None
        
        # Refresh UI
        load_sidebar_items(search_entry.get())
        show_empty_placeholder()
        platform_listbox.selection_clear(0, tk.END)

def analyze_password(event=None):
    password = pwd_entry.get()
    
    score, suggestions = check_password_strength(password)
    
    # Update progress bar
    progress['value'] = score
    
    # Determine strength styling
    if len(password) == 0:
        result_label.config(text="ENTER A PASSWORD", foreground="gray")
        security_label.config(text="Security Level: Waiting for input", foreground="gray")
    elif score <= 40:
        result_label.config(text="WEAK PASSWORD", foreground="red")
        security_label.config(text="Security Level: Basic Security", foreground="red")
    elif score <= 80:
        result_label.config(text="MEDIUM PASSWORD", foreground="orange")
        security_label.config(text="Security Level: Moderate Security", foreground="orange")
    else:
        result_label.config(text="STRONG PASSWORD", foreground="#39ff14")
        security_label.config(text="Security Level: High Security", foreground="#39ff14")
        
    # Clear and fill suggestion textbox
    suggestion_box.config(state=NORMAL)
    suggestion_box.delete(1.0, tk.END)
    
    if len(password) == 0:
        suggestion_box.insert(tk.END, "Enter password characters to view security guidelines.")
    elif suggestions:
        for item in suggestions:
            suggestion_box.insert(tk.END, "• " + item + "\n")
    else:
        suggestion_box.insert(tk.END, "Excellent Password! Your password is secure.")
        
    suggestion_box.config(state=DISABLED)

def handle_generate_password():
    # 16-Character Password Generator with rare special characters (No consecutive duplicates)
    lowers = string.ascii_lowercase
    uppers = string.ascii_uppercase
    digits = string.digits
    common_specials = "!@#$%^&*"
    rare_specials = "\"\';|+-"
    
    # Guarantee at least one from each class
    password_chars = [
        random.choice(lowers),
        random.choice(uppers),
        random.choice(digits),
        random.choice(common_specials),
        random.choice(rare_specials)
    ]
    
    all_pools = lowers + uppers + digits + common_specials + rare_specials
    
    # Fill remaining to reach exactly 16 characters
    while len(password_chars) < 16:
        password_chars.append(random.choice(all_pools))
        
    # Shuffle and verify there are no consecutive duplicates
    for _ in range(100):
        random.shuffle(password_chars)
        has_dup = False
        for i in range(len(password_chars) - 1):
            if password_chars[i] == password_chars[i+1]:
                has_dup = True
                break
        if not has_dup:
            break
    else:
        # Fallback to sequential generation with guarantee
        result = []
        for _ in range(16):
            choices = [c for c in all_pools if not result or c != result[-1]]
            result.append(random.choice(choices))
        password_chars = result
        
    generated_pass = "".join(password_chars)
    
    pwd_entry.delete(0, tk.END)
    pwd_entry.insert(0, generated_pass)
    analyze_password()

def handle_copy_password():
    pyperclip.copy(pwd_entry.get())
    status_label.config(text="✓ Password copied to clipboard!", foreground="cyan")
    root.after(3000, lambda: status_label.config(text=""))

def toggle_password_visibility():
    if show_var.get():
        pwd_entry.config(show="")
    else:
        pwd_entry.config(show="•")

# --- FRAME TRANSITIONS ---
def show_login_frame():
    manager_frame.pack_forget()
    login_frame.pack(fill=BOTH, expand=True)
    phone_entry.focus()

def show_manager_frame():
    login_frame.pack_forget()
    manager_frame.pack(fill=BOTH, expand=True)
    load_sidebar_items()
    show_empty_placeholder()

# ==============================================================================
# VIEW 1: LOGIN FRAME
# ==============================================================================
login_frame = tb.Frame(container)

login_inner = tb.Frame(login_frame)
login_inner.place(relx=0.5, rely=0.5, anchor=CENTER)

# Terminal Title
login_title = tb.Label(
    login_inner,
    text="Password Manager",
    font=("Consolas", 32, "bold"),
    foreground="#39ff14"
)
login_title.pack(pady=15)

login_cyber_text = tb.Label(
    login_inner,
    text=">> PASSWORD SECURITY TERMINAL <<",
    font=("Consolas", 12, "bold"),
    foreground="cyan"
)
login_cyber_text.pack(pady=10)

# Phone Input Box
phone_lbl = tb.Label(
    login_inner, 
    text="ENTER PHONE NUMBER:", 
    font=("Consolas", 10, "bold"), 
    foreground="gray"
)
phone_lbl.pack(anchor=W, pady=(20, 5))

phone_entry = tb.Entry(
    login_inner,
    width=35,
    font=("Consolas", 14),
    justify="center"
)
phone_entry.pack(ipady=3)

# Send OTP Button
send_otp_btn = tb.Button(
    login_inner,
    text="Send OTP Verification",
    bootstyle="info",
    width=30,
    command=handle_send_otp
)
send_otp_btn.pack(pady=15)

# OTP Input Box
otp_lbl = tb.Label(
    login_inner, 
    text="ENTER 6-DIGIT OTP CODE:", 
    font=("Consolas", 10, "bold"), 
    foreground="gray"
)
otp_lbl.pack(anchor=W, pady=(10, 5))

otp_entry = tb.Entry(
    login_inner,
    width=35,
    font=("Consolas", 14),
    justify="center",
    state=DISABLED
)
otp_entry.pack(ipady=3)

# Verify & Login Button
verify_btn = tb.Button(
    login_inner,
    text="Verify & Login",
    bootstyle="success",
    width=30,
    state=DISABLED,
    command=handle_verify_login
)
verify_btn.pack(pady=20)


# ==============================================================================
# VIEW 2: MAIN NOTEPAD-STYLE PASSWORD MANAGER FRAME
# ==============================================================================
manager_frame = tb.Frame(container)

# ---- SIDEBAR PANEL (LEFT) ----
sidebar = tb.Frame(manager_frame, bootstyle="dark", width=260)
sidebar.pack(side=LEFT, fill=Y, padx=(0, 2))
sidebar.pack_propagate(False)

# Sidebar Header Title
sidebar_header = tb.Label(
    sidebar,
    text="PASSWORDS",
    font=("Consolas", 16, "bold"),
    foreground="cyan",
    background="#1A1A1A"
)
sidebar_header.pack(pady=15)

# Search Bar
search_entry = tb.Entry(
    sidebar,
    font=("Consolas", 10),
    bootstyle="success"
)
search_entry.pack(fill=X, padx=12, pady=5)
search_entry.insert(0, "")
search_entry.bind("<KeyRelease>", on_search_key)

# Add New Button (Notepad Style "Create Note")
new_btn = tb.Button(
    sidebar,
    text="+ New Password",
    bootstyle="success-outline",
    command=handle_new_password
)
new_btn.pack(fill=X, padx=12, pady=10)

# List Frame (with scrollbar)
list_frame = tb.Frame(sidebar)
list_frame.pack(fill=BOTH, expand=True, padx=8, pady=5)

list_scroll = tb.Scrollbar(list_frame, orient=VERTICAL)
list_scroll.pack(side=RIGHT, fill=Y)

platform_listbox = tk.Listbox(
    list_frame,
    font=("Consolas", 11, "bold"),
    bg="#111111",
    fg="#39ff14",
    selectbackground="#00bc8c",
    selectforeground="black",
    highlightcolor="cyan",
    highlightthickness=1,
    bd=0,
    yscrollcommand=list_scroll.set
)
platform_listbox.pack(side=LEFT, fill=BOTH, expand=True)
list_scroll.config(command=platform_listbox.yview)

platform_listbox.bind("<<ListboxSelect>>", on_select_org)


# ---- MAIN EDITOR CONTENT PANEL (RIGHT) ----
editor_panel = tb.Frame(manager_frame)
editor_panel.pack(side=RIGHT, fill=BOTH, expand=True)

# Frame A: Empty State Placeholder
placeholder_frame = tb.Frame(editor_panel)
placeholder_label = tb.Label(
    placeholder_frame,
    text="Select a platform from the left\nor click '+ New Password' to create one.",
    font=("Consolas", 13, "bold"),
    foreground="gray",
    justify="center"
)
placeholder_label.place(relx=0.5, rely=0.5, anchor=CENTER)

# Frame B: Active Password Form Editor
editor_form_frame = tb.Frame(editor_panel)

# Form Fields Frame
form_inner = tb.Frame(editor_form_frame)
form_inner.pack(fill=BOTH, expand=True)

# 1. Organization Field
org_lbl = tb.Label(
    form_inner,
    text="PLATFORM / ORGANIZATION NAME",
    font=("Consolas", 11, "bold"),
    foreground="cyan"
)
org_lbl.pack(anchor=W, pady=(5, 5))

org_entry = tb.Entry(
    form_inner,
    font=("Consolas", 13),
    bootstyle="info"
)
org_entry.pack(fill=X, ipady=3, pady=(0, 15))

# 2. Password Entry
pwd_lbl = tb.Label(
    form_inner,
    text="PASSWORD ENTRY",
    font=("Consolas", 11, "bold"),
    foreground="cyan"
)
pwd_lbl.pack(anchor=W, pady=(5, 5))

pwd_frame = tb.Frame(form_inner)
pwd_frame.pack(fill=X)

pwd_entry = tb.Entry(
    pwd_frame,
    font=("Consolas", 14),
    show="•"
)
pwd_entry.pack(side=LEFT, fill=X, expand=True, ipady=3)
pwd_entry.bind("<KeyRelease>", analyze_password)

# Show/Hide Toggle
show_var = tk.BooleanVar(value=False)
show_btn = tb.Checkbutton(
    form_inner,
    text="Show Password Text",
    variable=show_var,
    command=toggle_password_visibility,
    bootstyle="success-round-toggle"
)
show_btn.pack(anchor=W, pady=10)

# 3. Strength Results
result_label = tb.Label(
    form_inner,
    text="ENTER A PASSWORD",
    font=("Consolas", 16, "bold"),
    foreground="gray"
)
result_label.pack(pady=10)

progress = tb.Progressbar(
    form_inner,
    length=500,
    maximum=100,
    bootstyle="success-striped"
)
progress.pack(fill=X, pady=5)

security_label = tb.Label(
    form_inner,
    text="Security Level: Waiting for input",
    font=("Consolas", 11, "bold"),
    foreground="gray"
)
security_label.pack(pady=5)

# Suggestions Text Box
suggestion_lbl = tb.Label(
    form_inner,
    text="SECURITY SUGGESTIONS",
    font=("Consolas", 10, "bold"),
    foreground="gray"
)
suggestion_lbl.pack(anchor=W, pady=(10, 2))

suggestion_box = tk.Text(
    form_inner,
    height=5,
    font=("Consolas", 11),
    bg="#111111",
    fg="#39ff14",
    insertbackground="white",
    bd=1,
    relief="solid"
)
suggestion_box.pack(fill=X, pady=(0, 15))
suggestion_box.insert(tk.END, "Enter password characters to view security guidelines.")
suggestion_box.config(state=DISABLED)

# Action Buttons bar
actions_inner = tb.Frame(form_inner)
actions_inner.pack(fill=X, pady=10)

gen_btn = tb.Button(
    actions_inner,
    text="Generate Secure Password",
    bootstyle="success",
    command=handle_generate_password
)
gen_btn.grid(row=0, column=0, padx=(0, 10))

copy_pwd_btn = tb.Button(
    actions_inner,
    text="Copy to Clipboard",
    bootstyle="info",
    command=handle_copy_password
)
copy_pwd_btn.grid(row=0, column=1, padx=10)

save_btn = tb.Button(
    actions_inner,
    text="Save Password",
    bootstyle="warning",
    command=handle_save_password
)
save_btn.grid(row=0, column=2, padx=10)

delete_btn = tb.Button(
    actions_inner,
    text="Delete Platform",
    bootstyle="danger-outline",
    command=handle_delete_password,
    state=DISABLED
)
delete_btn.grid(row=0, column=3, padx=10)

# Quick Toast Status Label
status_label = tb.Label(
    form_inner,
    text="",
    font=("Consolas", 11, "bold"),
    foreground="cyan"
)
status_label.pack(pady=5)

# --- START APP IN LOGIN VIEW ---
show_login_frame()
root.mainloop()