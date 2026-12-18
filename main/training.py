"""
CyberResQ Academy ("Training Vertices") course content.

Each module has short lessons, red flags to remember, and a quiz. The quiz
answers are checked in the browser (this is a learning tool, not an exam), and
progress is kept in the visitor's localStorage, so no account is needed.
"""

MODULES = [
    {
        "slug": "cyber-hygiene",
        "title": "Cyber Hygiene 101",
        "tagline": "The daily habits that stop most attacks before they start.",
        "level": "Beginner",
        "minutes": 8,
        "xp": 100,
        "icon": "fa-shield-halved",
        "color": "#68ccd9",
        "lessons": [
            {
                "title": "Passwords that actually protect you",
                "body": "Attackers rarely 'guess' passwords. They reuse passwords leaked from other sites. One leak can open every account that shares the same password.",
                "points": [
                    "Use a different password for every important account.",
                    "Prefer long passphrases (4+ random words) over short complex strings.",
                    "Let a password manager remember them for you.",
                ],
            },
            {
                "title": "Turn on two-factor authentication (2FA)",
                "body": "2FA means a stolen password alone is not enough. Turn it on for email first: whoever controls your email can reset everything else.",
                "points": [
                    "Prefer an authenticator app over SMS codes where possible.",
                    "Never share an OTP with anyone, even someone claiming to be the bank.",
                    "Save your backup codes somewhere offline.",
                ],
            },
            {
                "title": "Updates and backups",
                "body": "Most malware exploits bugs that already have a fix. Updates close those doors. Backups make ransomware and lost phones an inconvenience instead of a disaster.",
                "points": [
                    "Enable automatic updates on phone, laptop and browser.",
                    "Install apps only from the Play Store or App Store.",
                    "Follow 3-2-1: three copies, two kinds of storage, one kept offline.",
                ],
            },
        ],
        "red_flags": [
            "Reusing one password across email, banking and social media",
            "Ignoring 'update available' prompts for weeks",
            "Installing APK files sent over WhatsApp or SMS",
        ],
        "quiz": [
            {
                "q": "Which account should you secure with 2FA first?",
                "options": ["Your gaming account", "Your email account", "Your food delivery app", "Your music app"],
                "answer": 1,
                "explain": "Email is the master key: password resets for almost every other account go there.",
            },
            {
                "q": "What makes a password strong?",
                "options": ["Your name plus your birth year", "A short word with a symbol, like 'P@ss1'", "A long, unique passphrase of random words", "The same strong password everywhere"],
                "answer": 2,
                "explain": "Length and uniqueness matter most. A strong password reused everywhere becomes weak the moment one site leaks it.",
            },
            {
                "q": "A friend sends you 'WhatsApp-Gold.apk' to unlock new features. What should you do?",
                "options": ["Install it, it's from a friend", "Delete it and tell your friend their account may be compromised", "Forward it to other friends", "Install it but deny permissions"],
                "answer": 1,
                "explain": "Apps outside official stores are a common way to spread malware, and friends' accounts are often hijacked to send them.",
            },
            {
                "q": "What does the 3-2-1 backup rule mean?",
                "options": ["Back up 3 times a day", "3 copies, 2 storage types, 1 offline or off-site", "3 passwords, 2 emails, 1 phone", "Back up every 3 weeks"],
                "answer": 1,
                "explain": "Keeping one copy offline means ransomware cannot encrypt it too.",
            },
            {
                "q": "Someone calling from 'your bank' asks for the OTP you just received. You should:",
                "options": ["Share it, they already know your name", "Share only half of it", "Refuse and hang up; banks never ask for OTPs", "Ask them to call back later"],
                "answer": 2,
                "explain": "No genuine bank, wallet or government official will ever ask for your OTP, PIN or password.",
            },
        ],
    },
    {
        "slug": "spot-the-phish",
        "title": "Spot the Phish",
        "tagline": "Read links, senders and urgency like an analyst.",
        "level": "Beginner",
        "minutes": 10,
        "xp": 120,
        "icon": "fa-fish-fins",
        "color": "#f9b75c",
        "lessons": [
            {
                "title": "Phishing runs on emotion",
                "body": "Phishing messages try to make you act before you think: fear (account blocked), greed (you won a prize) or urgency (pay in 2 hours). Pressure is the biggest red flag of all.",
                "points": [
                    "Pause whenever a message demands immediate action.",
                    "Contact the company yourself through its official app or website.",
                    "Treat unexpected attachments and links as suspicious by default.",
                ],
            },
            {
                "title": "Reading a link like a pro",
                "body": "The real website is the part right before the first single '/'. In 'https://sbi.co.in.verify-kyc.xyz/login' the real site is verify-kyc.xyz, not SBI.",
                "points": [
                    "Look for look-alike spellings: paypa1, amaz0n, hdfcbank-support.",
                    "A padlock (HTTPS) only means the connection is encrypted, not that the site is honest.",
                    "Shortened links (bit.ly etc.) hide the destination; expand them before trusting.",
                ],
            },
            {
                "title": "SMS, WhatsApp and calls",
                "body": "Smishing (SMS) and vishing (voice calls) use the same tricks: fake KYC updates, electricity disconnections, parcel holds and refund offers.",
                "points": [
                    "Indian banks send SMS from registered sender IDs, never from 10-digit mobile numbers.",
                    "Report suspected fraud calls and messages on Sanchar Saathi (Chakshu).",
                    "Use the CyberResQ Message Analyzer and URL Scan to double-check.",
                ],
            },
        ],
        "red_flags": [
            "'Your account will be blocked today, update KYC now'",
            "Sender address that almost matches a real brand",
            "Links whose real domain is not the company's official domain",
        ],
        "quiz": [
            {
                "q": "In 'https://hdfcbank.com.secure-login.top/verify', which site would you actually be visiting?",
                "options": ["hdfcbank.com", "secure-login.top", "verify", "It is safe because it has https"],
                "answer": 1,
                "explain": "The registered domain is the part right before the first '/': secure-login.top. 'hdfcbank.com' is just a subdomain label meant to fool you.",
            },
            {
                "q": "What does the padlock (HTTPS) in the address bar guarantee?",
                "options": ["The site is owned by a real company", "The site is safe from scams", "Your connection to the site is encrypted", "The government verified the site"],
                "answer": 2,
                "explain": "Scam sites get free HTTPS certificates too. The padlock says nothing about honesty.",
            },
            {
                "q": "An SMS from +91 98xxxxxx21 says your electricity will be cut tonight unless you call an 'officer'. This is most likely:",
                "options": ["A real notice from the electricity board", "A vishing/smishing scam", "A government awareness drive", "A delivery update"],
                "answer": 1,
                "explain": "Utilities don't threaten same-night disconnection from personal mobile numbers. Check with your provider's official app or helpline.",
            },
            {
                "q": "What is the single strongest phishing signal?",
                "options": ["The message contains a logo", "The message creates urgency or fear to make you act fast", "The message is in English", "The message mentions your city"],
                "answer": 1,
                "explain": "Logos are easy to copy. Pressure to act immediately is the common thread in nearly every phishing attempt.",
            },
            {
                "q": "You clicked a phishing link and typed your net-banking password. What first?",
                "options": ["Wait and see if money is taken", "Change the password, call your bank, and report on 1930 / cybercrime.gov.in", "Delete the SMS", "Uninstall the browser"],
                "answer": 1,
                "explain": "Speed matters: secure the account, alert the bank so it can freeze transactions, and report so the money trail can be traced.",
            },
        ],
    },
    {
        "slug": "upi-payment-fraud",
        "title": "UPI & Payment Fraud",
        "tagline": "Collect requests, QR traps and fake customer care.",
        "level": "Intermediate",
        "minutes": 9,
        "xp": 140,
        "icon": "fa-indian-rupee-sign",
        "color": "#10b981",
        "lessons": [
            {
                "title": "The golden rule of UPI",
                "body": "You never need to enter your UPI PIN or scan a QR code to RECEIVE money. A PIN is only ever needed to SEND money. Any request that says otherwise is a scam.",
                "points": [
                    "Read every collect request: 'Pay' means money leaves your account.",
                    "Decline requests from people you don't know.",
                    "Scanning a QR code is almost always for paying, not receiving.",
                ],
            },
            {
                "title": "Fake customer care and refunds",
                "body": "Scammers publish fake helpline numbers on search results and social media. When you call for a refund, they ask you to install a screen-sharing app or 'approve' a request.",
                "points": [
                    "Get helpline numbers only from the official app or website.",
                    "Never install AnyDesk, TeamViewer or similar apps at a caller's request.",
                    "Refunds go back automatically; they never need your PIN.",
                ],
            },
            {
                "title": "Marketplace and 'accidental transfer' tricks",
                "body": "On OLX-style marketplaces, fake buyers 'pay in advance' with a QR code that actually takes your money. Others claim they sent money by mistake and pressure you to return it.",
                "points": [
                    "Verify any incoming credit in your bank app, not in an SMS or screenshot.",
                    "Be wary of buyers claiming to be army officers posted far away.",
                    "Report fraud immediately on 1930; the first hours matter most.",
                ],
            },
        ],
        "red_flags": [
            "'Enter your PIN to receive the cashback'",
            "A buyer who insists you scan their QR code",
            "A 'support agent' asking you to install a screen-sharing app",
        ],
        "quiz": [
            {
                "q": "When do you need to enter your UPI PIN?",
                "options": ["To receive money", "To send money", "To check a cashback offer", "To accept a refund"],
                "answer": 1,
                "explain": "The PIN authorises money leaving your account. Receiving money never needs it.",
            },
            {
                "q": "A buyer on a marketplace sends a QR code 'so you can receive the payment'. What happens if you scan and enter your PIN?",
                "options": ["You receive the money", "Money is taken from your account", "Nothing happens", "The QR code verifies the buyer"],
                "answer": 1,
                "explain": "QR codes are for paying. Scanning one and entering your PIN sends your money to the scammer.",
            },
            {
                "q": "Where should you find a company's customer care number?",
                "options": ["The first search result", "A comment on social media", "The official app or website", "A number in a forwarded message"],
                "answer": 2,
                "explain": "Fake helplines are planted in search results and social media. Use the official app or website only.",
            },
            {
                "q": "A 'support agent' asks you to install AnyDesk to fix a failed refund. This lets them:",
                "options": ["Speed up the refund", "See and control your screen, including OTPs", "Verify your identity", "Block scammers"],
                "answer": 1,
                "explain": "Screen-sharing apps give the caller full view, and sometimes control, of your phone, including banking apps and OTPs.",
            },
            {
                "q": "What is the national cybercrime helpline number in India?",
                "options": ["100", "1930", "112", "1098"],
                "answer": 1,
                "explain": "Call 1930 or report at cybercrime.gov.in as soon as possible; quick reporting helps freeze the stolen money.",
            },
        ],
    },
    {
        "slug": "digital-arrest",
        "title": "Digital Arrest & Impersonation",
        "tagline": "Fake police, CBI and courier calls, decoded.",
        "level": "Intermediate",
        "minutes": 8,
        "xp": 140,
        "icon": "fa-user-secret",
        "color": "#ef4444",
        "lessons": [
            {
                "title": "There is no such thing as a 'digital arrest'",
                "body": "Indian law has no procedure for arresting someone over a video call. Real police, CBI, ED or customs officers do not keep you on Skype or WhatsApp video, and they never ask for money to 'clear your name'.",
                "points": [
                    "Uniforms, badges and 'police station' backgrounds on video are easy to fake.",
                    "Being told not to tell family or disconnect the call is a manipulation tactic.",
                    "Government agencies never ask you to transfer money for 'verification'.",
                ],
            },
            {
                "title": "How the script usually goes",
                "body": "It starts with a parcel 'containing drugs' in your name, a SIM 'linked to money laundering', or an Aadhaar 'misused in a crime'. The call is transferred to a fake officer who threatens arrest unless you pay.",
                "points": [
                    "Hang up. You can always call your local police station yourself.",
                    "Check any claim through official numbers, not ones the caller gives you.",
                    "Talk to a family member; isolation is what the scammer needs.",
                ],
            },
            {
                "title": "If it has already happened",
                "body": "Victims are often too scared or embarrassed to report. Reporting fast is the best chance of recovering money, and it protects the next person.",
                "points": [
                    "Call 1930 immediately and file a complaint on cybercrime.gov.in.",
                    "Keep screenshots of calls, numbers, IDs shown and payment receipts.",
                    "Report the numbers on Sanchar Saathi (Chakshu).",
                ],
            },
        ],
        "red_flags": [
            "'Stay on video call, you are under digital arrest'",
            "'Don't tell anyone, this is a confidential investigation'",
            "Requests to move money to a 'safe' government account",
        ],
        "quiz": [
            {
                "q": "Can Indian police legally arrest you over a video call?",
                "options": ["Yes, it's called a digital arrest", "Only the CBI can", "No, there is no such legal procedure", "Only for cybercrimes"],
                "answer": 2,
                "explain": "'Digital arrest' is a scam invention. Real arrests follow legal procedure in person.",
            },
            {
                "q": "A caller says a parcel with drugs was booked with your Aadhaar and transfers you to 'Mumbai Police'. Best response?",
                "options": ["Cooperate and share your bank details", "Pay the fine to avoid arrest", "Hang up and verify with your local police yourself", "Stay on the call but don't speak"],
                "answer": 2,
                "explain": "Transferring you to a 'police officer' is part of the script. Disconnect and call the police on a number you look up yourself.",
            },
            {
                "q": "Why do scammers insist you tell no one and stay on camera?",
                "options": ["It's standard police procedure", "To keep you isolated and stop anyone from warning you", "To record evidence", "For your safety"],
                "answer": 1,
                "explain": "Isolation and constant pressure stop you from thinking clearly or asking someone who would spot the scam.",
            },
            {
                "q": "An 'officer' asks you to transfer savings to an RBI account for verification and promises to return it. This is:",
                "options": ["A normal investigation step", "A scam: agencies never ask for money transfers", "Legal under the IT Act", "Only a problem above ₹1 lakh"],
                "answer": 1,
                "explain": "No agency 'verifies' money by asking you to transfer it. Once sent, it is quickly moved through mule accounts.",
            },
            {
                "q": "You realise you were scammed an hour ago. What is the most useful thing to do now?",
                "options": ["Wait to see if they return the money", "Call 1930 and file on cybercrime.gov.in right away", "Post about it on social media first", "Change your phone number"],
                "answer": 1,
                "explain": "Quick reports let banks put holds on the stolen money before it is withdrawn.",
            },
        ],
    },
    {
        "slug": "investment-job-scams",
        "title": "Investment & Task Scams",
        "tagline": "The scam behind most money lost in India.",
        "level": "Intermediate",
        "minutes": 9,
        "xp": 150,
        "icon": "fa-chart-line",
        "color": "#a78bfa",
        "lessons": [
            {
                "title": "Too-good-to-be-true returns",
                "body": "Fake trading groups on WhatsApp and Telegram show screenshots of huge profits and 'expert' tips. You are moved to a fake app where your balance grows on screen, but you can never withdraw it.",
                "points": [
                    "Guaranteed high returns do not exist in real markets.",
                    "Only use SEBI-registered brokers and check registration on the SEBI website.",
                    "If withdrawing needs a 'tax' or 'fee' first, the money is already gone.",
                ],
            },
            {
                "title": "Task-based job scams",
                "body": "It starts with easy paid tasks: like videos, rate hotels, follow pages. Small payments build trust. Then 'prepaid tasks' ask you to deposit money to unlock bigger earnings.",
                "points": [
                    "Real jobs never ask you to pay to work.",
                    "Early small payouts are bait, not proof of legitimacy.",
                    "Be suspicious of recruiters who only talk on Telegram.",
                ],
            },
            {
                "title": "Sunk cost is the trap",
                "body": "Victims keep paying because stopping feels like losing what they've already put in. Scammers exploit this with 'one last fee'.",
                "points": [
                    "Stop paying the moment withdrawals are blocked.",
                    "Talk to someone you trust before any further payment.",
                    "Report on 1930 with transaction IDs and chat screenshots.",
                ],
            },
        ],
        "red_flags": [
            "'Earn ₹5,000 a day by liking YouTube videos'",
            "Trading apps not available on official stores",
            "'Pay 20% tax to withdraw your profit'",
        ],
        "quiz": [
            {
                "q": "A Telegram group promises 'guaranteed 30% monthly returns'. This is:",
                "options": ["A great opportunity", "A strong sign of an investment scam", "Normal for crypto", "Fine if others share profit screenshots"],
                "answer": 1,
                "explain": "Guaranteed high returns are the hallmark of investment fraud. Profit screenshots are easily faked.",
            },
            {
                "q": "You earned ₹150 for liking videos. Now they ask you to deposit ₹5,000 for a 'premium task'. You should:",
                "options": ["Pay, since they paid you before", "Stop: paying to work is a scam", "Pay a smaller amount", "Ask for a discount"],
                "answer": 1,
                "explain": "The small early payment was bait to make the bigger deposit feel safe.",
            },
            {
                "q": "A trading app shows a big balance but asks for a 'withdrawal tax' first. What does this mean?",
                "options": ["Normal tax rules", "The balance is fake and the money is likely gone", "You must pay GST", "Your KYC is incomplete"],
                "answer": 1,
                "explain": "Real platforms deduct taxes from the payout; they don't demand fresh deposits to release your money.",
            },
            {
                "q": "How can you check whether an investment adviser or broker is legitimate?",
                "options": ["Check their follower count", "Check SEBI's registered intermediaries list", "Ask them for an ID card photo", "Look at testimonials in their group"],
                "answer": 1,
                "explain": "SEBI publishes lists of registered brokers and advisers. Followers and testimonials can be bought or faked.",
            },
            {
                "q": "Why do victims keep paying even after warning signs appear?",
                "options": ["Because returns are guaranteed", "The sunk-cost trap: hoping to recover what's already lost", "Because it's legal", "Because banks approve it"],
                "answer": 1,
                "explain": "Scammers keep inventing 'one last fee'. Recognising the sunk-cost trap is how you stop the losses.",
            },
        ],
    },
    {
        "slug": "ransomware-malware",
        "title": "Ransomware & Malware",
        "tagline": "How infections start and how to be unbreakable.",
        "level": "Advanced",
        "minutes": 10,
        "xp": 160,
        "icon": "fa-virus",
        "color": "#fb7185",
        "lessons": [
            {
                "title": "How malware gets in",
                "body": "Most infections need you to open the door: a booby-trapped attachment, a cracked game or software, a fake APK, or an outdated system with a known bug.",
                "points": [
                    "Be careful with .exe, .apk, .scr and macro-enabled Office files.",
                    "Avoid pirated software; it's a favourite way to spread malware.",
                    "Keep the OS, browser and antivirus updated.",
                ],
            },
            {
                "title": "What ransomware does",
                "body": "Ransomware encrypts your files and demands payment, often in crypto, for the key. Modern gangs also steal data first and threaten to leak it.",
                "points": [
                    "Paying doesn't guarantee recovery and funds the next attack.",
                    "Disconnect an infected device from Wi-Fi and networks immediately.",
                    "Report incidents to CERT-In and the cybercrime portal.",
                ],
            },
            {
                "title": "Making yourself unbreakable",
                "body": "If you have a clean, offline backup, ransomware loses its power: you wipe and restore instead of paying.",
                "points": [
                    "Keep an offline or versioned backup and test restoring from it.",
                    "Use a standard (non-admin) account for daily work.",
                    "Enable built-in protection such as Windows Defender or Play Protect.",
                ],
            },
        ],
        "red_flags": [
            "'Invoice.pdf.exe' or documents asking you to 'Enable content'",
            "Cracked software and 'free premium' APKs",
            "Sudden file renames and ransom notes on the desktop",
        ],
        "quiz": [
            {
                "q": "Your laptop shows a ransom note and files won't open. First step?",
                "options": ["Pay quickly before the price rises", "Disconnect it from the internet and network", "Restart repeatedly", "Email the attackers"],
                "answer": 1,
                "explain": "Isolating the device stops the ransomware spreading to other devices and shared drives.",
            },
            {
                "q": "Which file is most suspicious as an email attachment?",
                "options": ["photo.jpg", "Invoice_March.pdf.exe", "notes.txt", "song.mp3"],
                "answer": 1,
                "explain": "A double extension hides an executable program behind what looks like a PDF.",
            },
            {
                "q": "What makes ransomware almost powerless against you?",
                "options": ["A strong Wi-Fi password", "An offline, tested backup", "Incognito mode", "Dark mode"],
                "answer": 1,
                "explain": "With a clean backup you can wipe and restore instead of paying.",
            },
            {
                "q": "Why is pirated software risky?",
                "options": ["It's slower", "It's a common way to hide malware", "It uses more battery", "It doesn't support Hindi"],
                "answer": 1,
                "explain": "Cracks and keygens often carry trojans and ransomware loaders.",
            },
            {
                "q": "Should you pay the ransom?",
                "options": ["Yes, always", "It is discouraged: no guarantee of recovery and it funds crime", "Only in crypto", "Only if the note looks official"],
                "answer": 1,
                "explain": "Many victims who pay never get working keys, and payment marks them as willing targets.",
            },
        ],
    },
    {
        "slug": "social-media-safety",
        "title": "Social Media & Sextortion",
        "tagline": "Privacy settings, fake profiles and what to do if threatened.",
        "level": "Advanced",
        "minutes": 9,
        "xp": 150,
        "icon": "fa-hashtag",
        "color": "#38bdf8",
        "lessons": [
            {
                "title": "Lock down what you share",
                "body": "Scammers build convincing stories from public posts: your school, workplace, family names and travel plans. Less public data means fewer believable lies.",
                "points": [
                    "Set profiles to private and review who can see old posts.",
                    "Avoid posting live locations, tickets or ID documents.",
                    "Turn on login alerts and 2FA for every social account.",
                ],
            },
            {
                "title": "Fake profiles and account takeovers",
                "body": "Cloned profiles of friends ask for urgent money. Hacked accounts send 'Is this you in this video?' links that steal more logins.",
                "points": [
                    "Confirm money requests with a phone call to the real person.",
                    "Report and block cloned profiles; warn your contacts.",
                    "Never log in through a link sent in a DM.",
                ],
            },
            {
                "title": "Sextortion: you are not alone",
                "body": "Some scammers start a video call with an explicit recording, then threaten to share edited clips unless paid. Paying almost always leads to more demands.",
                "points": [
                    "Don't pay and don't negotiate. Stop responding.",
                    "Save evidence, then report the account on the platform and on cybercrime.gov.in.",
                    "StopNCII.org can help block intimate images from being shared on major platforms.",
                ],
            },
        ],
        "red_flags": [
            "A 'friend' urgently asking for money by DM only",
            "Unknown video calls right after accepting a new follower",
            "'Is this you?' links in messages",
        ],
        "quiz": [
            {
                "q": "A friend's account messages you for ₹10,000 urgently. Best move?",
                "options": ["Send it, they're a friend", "Call the friend on their known number to confirm", "Send half", "Ask for their UPI ID"],
                "answer": 1,
                "explain": "Cloned and hacked accounts often ask for urgent money. A real phone call quickly confirms.",
            },
            {
                "q": "Someone threatens to leak a recorded video call unless you pay. You should:",
                "options": ["Pay quickly so it goes away", "Stop responding, keep evidence, and report it", "Negotiate a lower amount", "Delete your account and do nothing"],
                "answer": 1,
                "explain": "Paying invites more demands. Report it on the platform and on cybercrime.gov.in; help is available.",
            },
            {
                "q": "Which post gives scammers the most useful information?",
                "options": ["A sunset photo", "A photo of your boarding pass", "A meme", "A song recommendation"],
                "answer": 1,
                "explain": "Boarding passes reveal your name, booking reference and travel plans, which can be used to access or change bookings.",
            },
            {
                "q": "You get 'Is this you in this video? 😱' with a link from a contact. This is likely:",
                "options": ["A funny video", "A phishing attempt from a hacked account", "A platform notification", "A security warning"],
                "answer": 1,
                "explain": "These links lead to fake login pages that steal your account next.",
            },
            {
                "q": "What does StopNCII.org help with?",
                "options": ["Recovering hacked accounts", "Stopping intimate images being shared on partner platforms", "Getting refunds", "Blocking spam calls"],
                "answer": 1,
                "explain": "It creates a digital fingerprint of the image on your device so partner platforms can block it, without uploading the image itself.",
            },
        ],
    },
]

MODULES_BY_SLUG = {m["slug"]: m for m in MODULES}

RANKS = [
    {"min_xp": 0, "title": "Rookie"},
    {"min_xp": 200, "title": "Aware Citizen"},
    {"min_xp": 450, "title": "Scam Spotter"},
    {"min_xp": 700, "title": "Threat Hunter"},
    {"min_xp": 960, "title": "Cyber Guardian"},
]

PASS_PERCENT = 80


def total_xp():
    return sum(m["xp"] for m in MODULES)
