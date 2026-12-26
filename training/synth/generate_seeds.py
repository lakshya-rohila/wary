"""Regenerate seed_scams.jsonl and seed_hard_negatives.jsonl from templates.

Deterministic (fixed seed). All scam links are invented lookalike domains,
reserved documentation IPs, or random short links; phone numbers use the
fictional ranges reserved for drama (US 555-01xx, UK 07700 900xxx, AU 0491 570 xxx).
"""
import json, os, random, re, string, sys

R = random.Random(20261226)
OUT = os.path.dirname(os.path.abspath(__file__)) + "/"

def rs(n, chars=string.ascii_letters + string.digits):
    return "".join(R.choice(chars) for _ in range(n))

G = {
    "N": ["Sarah", "Tom", "Priya", "James", "Emma", "Ahmed", "Chloe", "Daniel", "Aisha", "Liam", "Mei", "Olivia", "Raj", "Grace", "Ben", "Fatima", "Jack", "Sophie", "Wei", "Tunde", "Hannah", "Arjun", "Mia", "Chris"],
    "SHORT": [lambda: "bit.ly/" + rs(7), lambda: "tinyurl.com/" + rs(8, string.ascii_lowercase + string.digits),
              lambda: "is.gd/" + rs(6), lambda: "cutt.ly/" + rs(7), lambda: "rb.gy/" + rs(6, string.ascii_lowercase + string.digits)],
    "IP": [lambda: f"http://{R.choice(['203.0.113', '198.51.100', '192.0.2'])}.{R.randint(2, 254)}/{R.choice(['verify', 'pay', 'login', 'track', 'secure'])}"],
    "C": [lambda: str(R.randint(100000, 999999))],
    "C4": [lambda: str(R.randint(1000, 9999))],
    "L": [lambda: str(R.randint(1000, 9999))],
    "P": [lambda: f"+1 (8{R.randint(0, 8)}{R.randint(0, 9)}) 555-01{R.randint(10, 99)}",
          lambda: f"07700 900{R.randint(100, 999)}",
          lambda: f"0491 570 {R.randint(100, 999)}",
          lambda: f"+44 7700 900{R.randint(100, 999)}",
          lambda: f"1-8{R.randint(0, 8)}{R.randint(0, 9)}-555-01{R.randint(10, 99)}"],
    "WA": [lambda: f"+1 (4{R.randint(0, 9)}{R.randint(0, 9)}) 555-01{R.randint(10, 99)}",
           lambda: f"+44 7700 900{R.randint(100, 999)}", lambda: f"+63 9{R.randint(10, 99)} 555 {R.randint(1000, 9999)}",
           lambda: f"+234 80{R.randint(1, 9)} 555 {R.randint(1000, 9999)}", lambda: f"+91 9{R.randint(1000, 9999)} 5{R.randint(1000, 9999)}"],
    "T": [lambda: R.choice(["US", "GB", "AU", "CA", "SG", "IN"]) + str(R.randint(10 ** 9, 10 ** 10 - 1)),
          lambda: "1Z" + rs(16, string.ascii_uppercase + string.digits), lambda: rs(2, string.ascii_uppercase) + str(R.randint(10 ** 8, 10 ** 9 - 1)) + "GB"],
    "FEE": ["$1.99", "$2.48", "$3.00", "£1.45", "£2.99", "€1.99", "A$2.15", "A$3.50", "C$1.85", "₹25", "₹49", "S$1.80", "$0.99", "£1.20"],
    "TOLLAMT": ["$4.15", "$6.99", "$11.69", "$3.95", "$12.51", "£12.50", "A$8.87", "C$14.20", "₹155", "$5.40"],
    "BIG": ["$4,850", "$12,300", "£2,750", "€5,000", "A$9,640", "₹2,45,000", "$850,000", "£1,000,000", "$1,500,000", "₹15,00,000", "C$7,200", "S$3,400"],
    "MID": ["$249.99", "$499", "£389.00", "€612.40", "A$799", "₹18,999", "$1,249.00", "£920.15", "C$560.00", "$89.97"],
    "REFUND": ["$356.40", "£287.56", "A$612.80", "C$478.20", "₹7,845", "$1,124.18", "£491.02", "€318.75"],
    "DAY": ["today", "within 24 hours", "within 12 hrs", "by midnight", "before 11:59pm", "in 48 hours", "today before 6PM"],
    "DATE": ["12/28", "28 Dec", "Jan 3", "03/01", "Dec 30", "15 Jan", "Feb 2"],
    "TIME": ["9:30am", "10:15 AM", "2:00pm", "3:45 PM", "11:00am", "4:20pm", "8:50am"],
    "STORE": ["Target", "Woolworths", "Tesco", "Walmart", "Shell", "Starbucks", "Coles", "Sainsbury's", "Uber", "Amazon", "Costco", "Lidl", "Big Bazaar", "FairPrice"],
    "SAMT": ["$42.10", "$7.85", "£23.40", "A$61.20", "€15.99", "₹1,240", "$128.67", "£6.50", "C$34.18", "S$18.90", "$3.25"],
    "WAGE": ["$2,184.50", "£1,962.33", "A$3,105.00", "C$2,410.75", "₹48,200", "$1,640.12"],
    "BANKN": ["Chase", "Barclays", "CommBank", "RBC", "HSBC", "NatWest", "Wells Fargo", "ANZ", "TD", "DBS", "Lloyds", "Monzo", "Capital One", "Westpac", "Scotiabank"],
}

def fill(t, slots):
    def rep(m):
        k = m.group(1)
        opts = slots.get(k) or G.get(k)
        if opts is None:
            raise KeyError(k)
        v = R.choice(opts)
        return v() if callable(v) else v
    # resolve repeatedly so slot values may contain placeholders
    for _ in range(3):
        t2 = re.sub(r"\{([A-Z0-9]+)\}", rep, t)
        if t2 == t:
            break
        t = t2
    return t

def build(cats, label, per_cat):
    rows, seen = [], set()
    for cat, spec in cats.items():
        slots = spec.get("slots", {})
        groups = spec["groups"]
        n = per_cat.get(cat, 31)
        base, extra = divmod(n, len(groups))
        for gi, templates in enumerate(groups):
            want = base + (1 if gi < extra else 0)
            got, tries, ti = 0, 0, 0
            while got < want and tries < 500:
                tries += 1
                t = templates[ti % len(templates)]
                ti += 1
                text = fill(t, slots)
                key = text.lower()
                if key in seen:
                    continue
                seen.add(key)
                rows.append({"text": text, "label": label, "category": cat, "source": "synthetic", "group": f"{cat}_{gi + 1:02d}"})
                got += 1
            if got < want:
                print("short", cat, gi + 1, got, want, file=sys.stderr)
    return rows

URLS = lambda doms: doms + ["{SHORT}"] * max(1, len(doms) // 4) + ["{IP}"]

SCAM = {
"parcel_delivery": {"slots": {"U": URLS(["usps-redelivery-help.com", "usps.parcel-hold.top", "evri.parcel-fee.top", "royalmail-reschedule.info", "auspost-tracking.click", "canadapost-redeliver.live", "dhl-express-customs.xyz", "indiapost-update.icu", "singpost-delivery.live", "fedex-fee-pay.top", "ups-misdelivery.click", "parcel-redirect-centre.info"]),
    "CO": ["USPS", "Royal Mail", "Evri", "AusPost", "Canada Post", "DHL", "India Post", "SingPost", "FedEx", "UPS", "Hermes", "DPD"],
    "COX": ["U5PS", "R0yal Mail", "EVRl", "Aus-Post", "DHL Expres", "lndia Post", "FedEX", "UP5"]},
 "groups": [
  ["{CO}: Your package is on hold due to an incomplete address. Please update within 24 hrs: {U}", "{CO}: We could not deliver your parcel {T} because the address is incomplete. Update here: {U}", "[{CO}] Package {T} cannot be delivered - missing house number. Confirm details: https://{U}"],
  ["{CO}: Your parcel has a {FEE} unpaid shipping fee. Pay now to avoid return to sender: {U}", "Your {CO} item is waiting. A redelivery fee of {FEE} is required. Pay here {U}", "{COX}: unpaid customs duty {FEE} on parcel {T}. Settle {DAY} or it will be returned {U}"],
  ["Hi, the courier tried to deliver your parcel today but nobody was home. Reschedule: {U}", "We missed you! Your {CO} delivery attempt failed. Choose a new time slot: {U} 📦", "Sorry we missed you 😔 Your parcel is at our depot. Book redelivery {DAY}: {U}"],
  ["{CO} Final Notice: Parcel {T} will be destroyed in 48h if not claimed. Claim: {U}", "FINAL WARNING!! your {COX} parcel will be returned to sender {DAY}. Act now {U}", "Last reminder: package held at warehouse for 5 days. Storage fee applies after {DATE}. {U}"],
  ["Your package has arrived at the warehouse but cannot be delivered due to incomplete address information. Please confirm your address in the link within 12 hours. {U} (Please reply Y, then exit the SMS and open it again to activate the link)", "The {CO} package has arrived at the warehouse and cannot be delivered due to incomplete address information. Please confirm your address in the link. {U} (Reply Y then reopen this message to activate the link)"],
  ["Customs: Your international parcel from China requires import tax of {FEE}. Pay to release: {U}", "{CO} Customs Dept: shipment {T} held. Import VAT {FEE} outstanding. Release here {U}", "Your overseas order is held at customs. Clearance charge {FEE}. Pay via {U} to release"],
  ["{N}, your order is out for delivery but we need you to verify your ID first: {U}", "Hello {N}, delivery driver here, couldnt find your flat. Can you confirm address on {U} thx", "Hi {N} its your delivery guy, parcel needs a signature, pls confirm slot at {U}"],
  ["Track your parcel {T}: {U}  Status: ON HOLD - action required", "Shipment notification: {T} | status: Address Error | Fix: {U}", "📦 Your parcel {T} is delayed. Click to see new delivery date & pay {FEE} priority fee: {U}"],
  ["Amaz0n Logistics: your package could not be delivered. Reply 1 to reschedule or visit {U}", "Amaz0n: delivery suspended due to unpaid fee {FEE}. update payment {U}", "AMZ Delivery: Your parcel is waiting at the local hub. Re-confirm delivery details {U}"],
 ]},
"unpaid_toll": {"slots": {"U": URLS(["ezpass-tolls-pay.top", "sunpass-balance.xyz", "fastrak-unpaid.click", "txtag-billing.live", "linkt-toll-notice.info", "407etr-payment.icu", "dartcharge-penalty.top", "fastag-kyc-update.click", "ipass-toll.live", "thetollroads-pay.xyz", "e-zpassny.com-tolls.top", "nc-quickpass-due.icu"]),
    "TA": ["E-ZPass", "SunPass", "FasTrak", "TxTag", "Linkt", "407 ETR", "Dart Charge", "FASTag", "Illinois Tollway", "The Toll Roads", "NC Quick Pass", "Toll Services"]},
 "groups": [
  ["{TA}: You have an outstanding toll balance of {TOLLAMT}. To avoid a late fee of $50.00 please pay {DAY}: {U}", "{TA} Notice: Unpaid toll {TOLLAMT} on your vehicle. Pay now to avoid penalties: {U}", "{TA}: our records show your vehicle has an unpaid toll of {TOLLAMT}. Settle {DAY} {U}"],
  ["FINAL NOTICE: {TA} toll violation. Failure to pay {TOLLAMT} will result in license suspension. {U}", "{TA}: Final reminder - unpaid tolls {TOLLAMT}. Your registration may be suspended. Pay at {U}", "Last notice from {TA}: pay {TOLLAMT} or your driving privileges will be suspended and the case sent to collections {U}"],
  ["(Toll Service) Your vehicle was detected on a toll road on {DATE}. Amount due {TOLLAMT}. {U}", "Toll Services: a toll charge of {TOLLAMT} for travel on {DATE} remains unpaid. Pay online {U}"],
  ["{TA}: we noticed an unpaid toll invoice. Reply Y then reopen the link to activate it. {U}", "{TA} payment due: {TOLLAMT}. (Reply Y and re-open this message to activate the link) {U}"],
  ["Dear customer, your {TA} account has been suspended due to unpaid balance {TOLLAMT}. Restore: {U}", "{TA}: Your account is deactivated. Update your card details to restore service {U}"],
  ["Your FASTag KYC is expired. Update {DAY} to avoid blacklisting of your FASTag: {U}", "FASTag Alert: wallet blocked due to incomplete KYC. Complete KYC now {U} or pay double toll", "Dear user ur FASTag will be deactivated today. Update KYC & PAN here {U}"],
  ["Dart Charge: you crossed without paying. Pay {TOLLAMT} now to avoid a £70 Penalty Charge Notice: {U}", "UK Toll Notice: Penalty Charge Notice for unpaid crossing. Pay reduced amount {TOLLAMT} {DAY}: {U}"],
  ["Linkt: Your toll payment of {TOLLAMT} failed. Please update payment info to avoid admin fee: {U}", "Linkt: An admin fee will be added unless outstanding tolls of {TOLLAMT} are paid. {U}"],
  ["State DMV & {TA}: Outstanding toll + late fees on your plate. Pay {TOLLAMT} to prevent vehicle registration hold. {U}", "DMV Notice: unpaid toll violation linked to your vehicle. Court date will be set if not paid {DAY} {U}"],
 ]},
"hi_mum_family": {"slots": {"M": ["Mum", "Mom", "Mama", "Dad", "Mummy", "Ma"], "WA": G["WA"]},
 "groups": [
  ["Hi {M}, I dropped my phone in the toilet 🙈 this is my new number. Text me on WhatsApp {WA}", "Hey {M} it's me, broke my phone, this is my new number. Save it and delete the old one x", "hi {M} i lost my phone this is my temporary number, can you message me on whatsapp?"],
  ["{M} I need a favour, I have to pay a bill today but my banking app is locked on the new phone. Can you pay it for me and I'll pay you back tomorrow? {BIG}", "Hi {M}, can you help me pay something urgently? My new phone isn't set up for online banking yet 😩 I'll send you the details", "{M} please can you transfer {MID} for me, my card is blocked until my new phone is verified. Will pay back tmrw I promise ❤️"],
  ["Hello {M}, it's me. Phone smashed, using a friend's. Can you send {MID} to this account, rent is due today 🙏", "{M} its me, I'm stuck, need {MID} for the rent today, can't access my bank. I'll explain later pls"],
  ["Hi {M} my phone broke, I'm using this number for now. Are you busy? I need to ask you something", "Hey {M}, you got a minute? New number btw. Need a quick favour", "{M}? It's me, new number. Can you chat now? Bit urgent"],
  ["Dad its me, I'm in trouble. I need {MID} for a lawyer, please don't tell mum. Send to the account I'll give you", "Grandma it's me, I got arrested after a car accident and need bail money {MID}. Please don't tell anyone, my lawyer will call you"],
  ["Hi {M} new number! Can you buy me Apple gift cards worth {MID} and send me photos of the codes? I'll pay you back", "{M} can you get 4 x $100 Google Play cards for me and send pics of the back? Need it for something urgent x"],
  ["Hi it's your son, the money needs to go to my friend's account because mine is frozen. Name: {N} Sort code 04-00-75 acc 1234XXXX. Thanks {M} love you", "Mum it's me, pls send to this account instead, mine has a limit on new device: Acc name {N}, BSB 062-000. Text me when done x"],
  ["Hey {M}, this is my new WhatsApp, my old one stopped working. Delete the old number. Can you send me money for a new phone? Will explain", "Hello {M} I'm abroad and my wallet got stolen. Can you send {MID} via Western Union to my friend {N}? Urgent please"],
  ["{M} have you done it yet?? I really need it before 3pm, they'll charge me late fees", "Have you sent it {M}? Please send screenshot when done. I'm panicking"],
 ]},
"job_task": {"slots": {"U": ["wa.me/{WA}", "t.me/hr_{SH}", "t.me/job_{SH}", "{SHORT}", "remote-jobs-hiring.top", "apply-taskhub.xyz", "earnfromhome-now.click"],
    "SH": [lambda: rs(6, string.ascii_lowercase + string.digits)], "PAY": ["$200-$500", "$300-$800", "£150-£400", "₹3000-₹8000", "A$250-A$600", "$120-$300", "₹5,000-15,000"],
    "PLAT": ["Amazon", "TikTok", "YouTube", "Shopee", "Google Maps", "Booking", "Airbnb", "Spotify"]},
 "groups": [
  ["Hi, I'm {N} from a recruitment agency. We have a part-time job, 60-90 mins a day, earn {PAY}/day. Interested? Add WhatsApp {U}", "Hello, we got your resume from an online job site. Flexible remote work, daily pay {PAY}. Reply YES to know more", "Good day! Part-time/full-time job available, work from home, salary {PAY} per day. Contact HR on {U}"],
  ["Earn {PAY} daily just by liking {PLAT} videos! No experience needed. Contact: {U}", "Simple task: like and subscribe to {PLAT} channels, get paid per task. Daily income {PAY}. Join {U}", "Hi! Do you want to earn money by giving 5-star reviews on {PLAT}? Each task pays $5-$10. WhatsApp {U}"],
  ["Congratulations! You've been selected for our remote data optimization role. Complete 40 tasks daily and earn {PAY}. Registration via {U}", "Our company is hiring app optimizers. Commission per task + bonus. You need to top up your account to unlock premium tasks. Details {U}"],
  ["Hi dear, the next set of tasks requires a deposit of {MID} to unlock. Once completed you will get your capital + 30% commission back", "Your account has a negative balance. Please recharge {MID} to complete the combo task and withdraw your earnings", "Dear member, your commission {MID} is ready but withdrawal needs a tax/clearance fee first. Pay to release"],
  ["[{PLAT} HR] Hello, we are looking for 50 part-timers. Salary {PAY}/day, age 23+. Add our coordinator on Telegram {U}", "{PLAT} Recruitment: online work opportunity for you 💼 earn {PAY} daily. Contact {U}"],
  ["Hello! I'm {N}, HR at a digital marketing firm. Can I take 2 mins of your time to introduce a part-time job?", "Hi, is this {N}? I saw your profile on a job site. Are you still looking for work? We have a flexible online position"],
  ["Mystery shopper wanted! Get paid $350 per assignment. We'll send you a check, deposit it, buy gift cards and keep $350. Reply APPLY", "Package forwarding job: receive parcels at home, repackage & reship. $40/parcel. Apply {U}"],
  ["Earn {PAY}/day typing captchas from your phone. Registration fee {FEE} only. {U}", "Work from home typing job, guaranteed income {PAY}/day. Pay {FEE} registration to start: {U}"],
  ["Hi, your application for Online Assistant has been approved! Kindly click the link to complete onboarding and receive {MID} sign-on bonus {U}", "Job Offer: Remote Customer Service, {PAY}/day. Send your bank details & ID copy to complete payroll setup via {U}"],
 ]},
"wrong_number_romance": {"slots": {},
 "groups": [
  ["Hi, is this {N}? We met at the conference last week", "Hey {N}, are we still on for golf this Saturday?", "Hello, is this {N}? It's been a long time, how are you?", "Hi {N}, did you get the documents I sent?"],
  ["Sorry, I think I have the wrong number. But you seem nice, where are you from?", "Oh sorry wrong number! I saved it wrongly. Since we met by fate, can we be friends? 😊", "So sorry, my mistake! I'm {N}, I live in Singapore. Nice to meet you anyway"],
  ["Hello, Mr. Wang said you had some wine you wanted to sell?", "Hi, my aunt gave me your number, she said you're a good dentist? Do you have appointments this week?", "Is this the yoga studio? I wanted to book a class for Thursday"],
  ["Good morning 🌸 Did you sleep well? I'm having breakfast now, what are you doing today?", "Hi dear, I just finished my workout. I think chatting with you is the best part of my day 😊", "Good evening! I just came back from my flower shop. What do you do for work?"],
  ["Hi {N}, my driver will pick you up at 7 tonight 🙂", "{N}, the dinner reservation at 8pm is confirmed. See you there", "Hey {N}, your table for 4 is ready this Friday, please confirm"],
  ["Haha sorry I don't know you. I'm {N}, I work in fashion design in Hong Kong. Can I add you on WhatsApp?", "Sorry wrong person. You have a cute profile pic 😄 can we keep chatting? I'm new to this city"],
  ["My uncle is a financial analyst, he teaches me to make extra income on the side. Last month I made $23,000. Do you want to learn?", "I usually do some gold trading with my uncle's guidance, it's very stable. I can show you how if you like 😊", "Actually I've been investing with a platform my mentor recommended, 15-20% weekly returns. Want me to send you the link?"],
  ["Hi, Linda introduced you to me, she said you're interested in the property in Melbourne?", "Hello, this is Coach {N}. The trial lesson you asked about is this Sunday, are you still available?"],
  ["Hey it's {N} from Tinder, my phone is buggy here, add me on WhatsApp instead? {WA}", "Hi it's {N} 😊 we matched on Hinge. I don't use the app much, text me here instead"],
 ]},
"crypto_investment": {"slots": {"U": URLS(["coinvault-pro.top", "btc-yield-max.xyz", "elonx-giveaway.live", "binancce-airdrop.click", "usdt-staking-global.icu", "trustwallet-sync.info", "metamask-verify-wallet.top", "aiquant-trade.live", "goldfx-signals.xyz"]),
    "COIN": ["BTC", "ETH", "USDT", "SOL", "Bitcoin", "XRP"], "PCT": ["15%", "30%", "200%", "5% daily", "40% weekly", "3x", "10x"]},
 "groups": [
  ["Invest {MID} and earn {BIG} in 7 days with our AI trading bot. Guaranteed profit! Join: {U}", "🚀 AI Quantum trading: turn $250 into $10,000 in 30 days. Limited spots: {U}", "Guaranteed returns of {PCT} with our {COIN} arbitrage robot. Zero risk. Sign up {U}"],
  ["{COIN} GIVEAWAY 🎉 Send 0.1 {COIN} and receive 0.2 {COIN} back instantly. Official event: {U}", "Celebrating 10M users! Double your {COIN} - send any amount to our wallet, get 2x back. {U}"],
  ["Your wallet has received an airdrop of 1,250 USDT. Claim before it expires: {U}", "Congrats! You're eligible for the $ARB airdrop worth {MID}. Connect wallet to claim {U}", "Pending {COIN} airdrop detected on your address. Verify & claim {DAY}: {U}"],
  ["MetaMask: Your wallet will be suspended unless you verify your seed phrase: {U}", "Trust Wallet: Unusual activity. Re-sync your wallet with your 12-word recovery phrase at {U}", "Wallet security alert: confirm your recovery phrase to avoid losing access {U}"],
  ["Join our VIP crypto signals group on Telegram, members made {PCT} profit this week 💰 {U}", "Free crypto signals from expert traders. {PCT} accuracy. Join our WhatsApp group now: {U}"],
  ["Your trading account has {BIG} profit. To withdraw you must pay 20% tax first ({MID}). Contact support", "Dear investor, your withdrawal is frozen. Pay the verification/anti-money-laundering fee of {MID} to unlock your funds", "Your profits are ready to withdraw but your credit score on the platform is low. Deposit {MID} to raise it"],
  ["Hi, I'm {N}, a crypto investment manager. I helped many clients earn {PCT} returns. Can I explain?", "Hello, I am a certified Bitcoin mining expert. Invest with me and earn weekly payouts. Interested?"],
  ["Recover your lost crypto! Our blockchain recovery team can get your funds back from scammers. Upfront fee {FEE}... DM {U}", "Lost money to a crypto scam? We are a licensed recovery agency. 98% success. Contact {U}"],
  ["Binancce: A withdrawal of 0.84 {COIN} was requested from your account. If this wasn't you, cancel here: {U}", "Coinbase Security: new login from Lagos, Nigeria. Not you? Secure account {U} or call {P}"],
 ]},
"bank_account_alert": {"slots": {"U": URLS(["secure-{BL}-verify.top", "{BL}-online-help.xyz", "{BL}.account-review.info", "{BL}-secure.click", "my{BL}-unlock.live", "{BL}-alerts.icu"]),
    "BL": ["chase", "barclays", "commbank", "rbc", "hsbc", "natwest", "wellsfargo", "anz", "tdbank", "dbs", "lloyds", "sbi", "hdfcbank", "westpac"],
    "BX": ["CHASE", "Barclays", "CommBank", "RBC Royal Bank", "HSBC", "NatWest", "Wells Fargo", "ANZ", "TD", "DBS", "Lloyds", "SBI", "HDFC Bank", "Westpac", "ICICI Bank"]},
 "groups": [
  ["{BX}: Your account has been temporarily locked due to suspicious activity. Verify your identity: {U}", "{BX} ALERT: unusual sign-in detected. Your online banking is restricted. Restore access {U}", "{BX}: We have blocked your card due to suspected fraud. Unlock here: {U}"],
  ["{BX}: Did you attempt a payment of {MID} to {N}? If NOT, call us immediately on {P}", "{BX} Fraud Alert: a transfer of {MID} is pending. Reply NO if you did not authorise or call {P}", "{BX}: New payee '{N}' added to your account. If this wasn't you call {P} now"],
  ["{BX}: A new device has been registered to your account. If this was not you, visit {U}", "{BX}: Your account was accessed from a new device (iPhone 15, London). Not you? {U}"],
  ["Dear customer your {BX} account will be BLOCKED today. Please update your KYC: {U}", "Dear {BX} user, your netbanking will be suspended. Update PAN card details {DAY} {U}", "{BX}: Ur a/c is put on hold due to incomplete KYC. Click {U} to update else a/c will be blocked"],
  ["{BX}: You have received a payment of {MID} which is on hold. Confirm your details to release it: {U}", "{BX}: Incoming transfer of {MID} pending. Accept here {U}"],
  ["This is {BX} fraud department. Your account is compromised. We will move your money to a safe account. Please answer when we call.", "{BX} Security: to protect your savings, transfer your balance to the secure holding account we will provide. Call {P}"],
  ["{BX}: Your debit card ending {L} has been suspended. To reactivate, verify your card details at {U}", "{BX}: card ending {L} restricted. Confirm card number, expiry and CVV at {U} to continue use"],
  ["Your {BX} reward points worth {MID} will expire today. Redeem now: {U}", "{BX}: Redeem your 5,240 reward points (worth {MID}) before they expire {DAY} {U}"],
  ["{BX}: Payment of {MID} to Apple.com/bill scheduled. Cancel at {U} if unrecognised", "{BX} notice - direct debit of {MID} set up to 'CRYPTO EXCHANGE LTD'. Cancel: {U}"],
 ]},
"otp_theft": {"slots": {"BX": ["your bank", "Chase", "PayPal", "WhatsApp", "Amazon", "Google", "Paytm", "Coinbase"]},
 "groups": [
  ["Hi, I accidentally sent my verification code to your number. Can you please send it back to me? It's a 6-digit code", "Sorry, I mistakenly sent a code to your phone, could you forward it to me pls? Thanks so much", "Hey! A code was just sent to you by mistake, it's mine, can you tell me what it is?"],
  ["This is {BX} security team. To stop the fraudulent transaction, please read me the code we just sent you.", "{BX} support: we sent a one-time passcode to verify you are the account owner. Reply with the code to cancel the unauthorised charge", "To reverse the payment of {MID}, reply with the OTP received. - {BX} Fraud Team"],
  ["Hi it's me, I'm trying to log in to WhatsApp on my new phone and it sent the code to you by accident. Can you send me the 6 digit code? Urgent", "Hey, it's {N}! WhatsApp sent my code to your number by mistake, can you forward the screenshot? 🙏"],
  ["Your {BX} account will be deactivated. To keep it active reply with the verification code sent to this number.", "Reply with the code {C} we sent to confirm you want to keep your {BX} account. Ignoring will close it"],
  ["Congrats! You won a {MID} voucher. To claim, share the OTP sent to your mobile with our agent", "Dear customer, your cashback of {MID} is ready. Share the OTP to receive it in your account"],
  ["Hi, I'm selling on Marketplace and want to make sure you're real. I'll send a Google Voice code, just tell me what it says", "Before I hold the item for you I need to verify you're not a bot. I'm sending a code to your phone, please send it back"],
  ["Electricity board: to avoid disconnection tonight, confirm the OTP sent to your number with our officer on {P}", "Your SIM will be blocked in 2 hours due to KYC. Share the OTP received with our executive to continue service"],
  ["Paytm KYC: an executive will call you. Please share the OTP for verification to avoid wallet suspension", "Amazon: your refund of {MID} is being processed. Our agent will call, please provide the OTP for verification"],
  ["Hello friend, I sent you a 6 digit code by mistake please return it to me, I need it to access my account. God bless", "pls can u send me the code u just got, my friend sent to ur number by mistake 😅"],
 ]},
"tax_refund_govt": {"slots": {"U": URLS(["irs-refund-claim.top", "hmrc-taxrefund.info", "ato-gov-refund.click", "cra-arc-deposit.live", "gov-uk-rebate.xyz", "incometax-refund-in.icu", "mygov-au-verify.top", "iras-refund-sg.live", "dvla-vehicle-tax.click", "usps-gov-notice.top", "ssa-benefit-review.info"]),
    "AG": ["IRS", "HMRC", "ATO", "CRA", "Income Tax Dept", "myGov", "IRAS", "GOV.UK", "Service Canada", "DVLA", "Social Security Administration"]},
 "groups": [
  ["{AG}: You are eligible for a tax refund of {REFUND}. Submit your claim here: {U}", "{AG} notice: after the last annual calculation you are due a refund of {REFUND}. Claim: {U}", "Your {AG} tax refund of {REFUND} is pending. Verify your bank details to receive it: {U}"],
  ["{AG}: You owe back taxes. Failure to pay {DAY} will result in arrest. Call {P} immediately", "This is the {AG}. A warrant has been issued for your arrest due to tax fraud. Call {P} to resolve", "Final notice from {AG}: outstanding tax liability {MID}. Legal action will begin unless paid {DAY}. {U}"],
  ["GOV.UK: You have not claimed your Cost of Living Payment of £301. Apply here: {U}", "GOV.UK: Your Winter Fuel Payment of £300 is ready. Confirm your details {U}", "GOV.UK: Energy bill rebate £400 has been approved for your household. Apply {U}"],
  ["DVLA: Your vehicle tax payment failed. Update your details to avoid a fine: {U}", "DVLA: our records show your vehicle is no longer taxed. Pay now to avoid a £1,000 fine: {U}", "DVLA: your driving licence will be revoked unless you verify your details {DAY} {U}"],
  ["myGov: You have a new message regarding your tax refund. Login to view: {U}", "myGov: your account has been suspended due to suspicious activity. Verify identity {U}", "ATO: Your tax return has been reviewed, you have an outstanding refund. Sign in via {U}"],
  ["CRA: You have received an e-transfer deposit of {REFUND}. Accept your deposit: {U}", "Canada Revenue Agency: GST/HST credit of {REFUND} pending. Confirm deposit {U}"],
  ["Income Tax Department: your refund of {REFUND} has been approved. Update account no. to receive: {U}", "Dear taxpayer, ITR refund {REFUND} could not be credited due to incorrect bank details. Update: {U}"],
  ["Social Security Administration: your SSN has been suspended due to suspicious activity. Call {P} to reactivate", "Your Social Security benefits will be stopped. Press 1 or call {P} to speak to an officer"],
  ["Court notice: You missed jury duty. A fine of {MID} must be paid {DAY} to avoid arrest. {U}", "Police: there is a pending fine of {MID} against your ID. Pay online to avoid a court summons {U}"],
 ]},
"account_suspended": {"slots": {"U": URLS(["netflix-billing-update.top", "appleid-verify-support.xyz", "paypal-resolution-center.info", "amazon-account-locked.click", "icloud-storage-full.live", "microsoft365-renew.icu", "disneyplus-payment.top", "spotify-premium-billing.xyz", "meta-copyright-appeal.live", "instagram-verify-badge.click"]),
    "SV": ["Netflix", "NetfIix", "Apple", "Apple ID", "PayPal", "PayPaI", "Amazon", "Amaz0n", "iCloud", "Microsoft", "Disney+", "Spotify", "Meta", "Instagram"]},
 "groups": [
  ["{SV}: Your account has been suspended due to a billing problem. Update your payment details: {U}", "{SV}: Your membership is on hold. We couldn't process your last payment. Update now {U}", "{SV}: Payment declined. Your subscription will be cancelled {DAY} unless you update your card {U}"],
  ["{SV}: Your account has been locked for security reasons. Confirm your information to unlock: {U}", "{SV} Security: we detected unusual activity and limited your account. Verify: {U}", "{SV}: someone tried to sign in to your account from Russia. Secure it now {U}"],
  ["Your iCloud storage is full! Your photos and videos will be deleted. Get 50GB free: {U}", "iCloud: Your photos will be permanently deleted in 24h due to an unpaid storage plan. Renew {U}"],
  ["{SV}: You have been charged {MID} for an order. If you did not make this purchase, call {P}", "{SV} Order Confirmation: iPhone 16 Pro {MID}. Not you? Cancel at {U} or call {P}", "Your {SV} subscription renewed for {MID}. To cancel and get a refund call {P}"],
  ["Meta Support: your page violated copyright and will be deleted in 24 hours. Appeal here: {U}", "Instagram: your account has been reported. Verify you are the owner to avoid deletion {U}", "Congrats! Your Instagram account is eligible for the blue badge. Apply {U}"],
  ["{SV}: Your Prime membership expires today. Renew for {FEE} to keep benefits: {U}", "{SV}: we are unable to renew your Prime. Update billing to avoid losing access {U}"],
  ["{SV} ID: your account was used to sign in to iCloud on a Windows PC. If not you, reset at {U}", "Your {SV} ID has been disabled. Restore access within 24 hrs {U}"],
  ["Hi, we noticed your {SV} account was used to purchase gift cards worth {MID}. Press 1 or call {P} to dispute", "{SV} Alert: Suspicious purchase of {MID} detected. Reply STOP or call fraud line {P}"],
  ["Microsoft: Your email password expires today. Keep current password: {U}", "Mailbox full: your Microsoft 365 account will stop receiving emails. Upgrade storage free {U}"],
 ]},
"prize_lottery": {"slots": {"U": URLS(["claim-winner-prize.top", "rewards-centre-claim.xyz", "lucky-draw-2026.live", "giftcard-winner.click", "survey-reward-now.icu", "bdo-lotto-claim.info"]),
    "BRN": ["Walmart", "Costco", "Coca-Cola", "Samsung", "Woolworths", "Tesco", "Jio", "Shopee", "WhatsApp", "Apple"]},
 "groups": [
  ["Congratulations! You have won {BIG} in the international lottery. To claim, send your full name, address and bank details", "CONGRATS!! Ur mobile number has won {BIG} in the UK National Lotto draw. Contact claims agent {N} on {P}", "Your number was selected in the Microsoft/Coca-Cola annual promo. Prize: {BIG}. Claim code WIN-{C4}"],
  ["{BRN}: You've been selected to receive a free gift card worth $1000! Claim now: {U}", "Congrats! You're today's lucky {BRN} shopper. Claim your $500 gift card: {U}", "{BRN} loyalty reward: you won an iPhone 16! Pay {FEE} shipping to receive it: {U}"],
  ["You've won a prize! Complete a short survey to claim your reward: {U}", "Thanks for being a loyal customer! Answer 3 questions and get a FREE Dyson: {U}"],
  ["KBC Lottery: Your number has won ₹25,00,000. Contact Mr. Rana Pratap on WhatsApp {WA} to claim", "Jio Lucky Draw: Congrats! You won ₹25 Lakh. Pay processing fee ₹15,000 to release prize money"],
  ["You have won a brand new car in our anniversary draw! To process delivery, pay the registration fee of {MID}", "Your prize of {BIG} is ready to release. Pay the clearance/insurance fee of {MID} first"],
  ["URGENT: Unclaimed prize of {BIG} in your name expires {DAY}. Reply CLAIM or visit {U}", "Final reminder: your {BIG} cash prize is unclaimed. Last chance: {U}"],
  ["WhatsApp Anniversary: you are one of 5 lucky winners of {BIG}. Contact our manager on {WA}", "Dear user, your WhatsApp number won {BIG} in the 2026 promo. Ref: WA/{C4}/26. Email claims agent with your details"],
  ["Hey! I just got a free $750 Cash App reward and you can too 🤑 {U}", "OMG I got a free PS5 from this giveaway, just pay shipping! try it {U}"],
  ["Dear Beneficiary, you have been approved for {BIG} compensation fund by the UN. Send your details to claim", "Attention: a sum of {BIG} has been allocated to you as a beneficiary. Contact our agent to receive"],
 ]},
"tech_support": {"slots": {"U": URLS(["windows-defender-alert.top", "apple-support-help.click", "norton-renewal-billing.xyz", "mcafee-subscription.live", "geeksquad-renew.info", "anydesk-support-help.icu"]),
    "SW": ["Norton", "McAfee", "Geek Squad", "Windows Defender", "Microsoft", "Apple Support", "Avast"]},
 "groups": [
  ["{SW}: Your annual subscription has been renewed for {MID}. If you wish to cancel, call {P} within 24 hours", "Thank you for renewing {SW} Total Protection. Amount {MID} will be debited. Questions? Call {P}", "{SW} Invoice #{C}: {MID} charged for auto-renewal. To get a refund call our billing desk {P}"],
  ["WARNING: Your device is infected with 5 viruses! Clean now: {U}", "Your iPhone has been hacked! Install the security app immediately to remove the threat: {U}", "Security Alert: Trojan detected on your device. Call Microsoft Support at {P} immediately"],
  ["Hi, this is Microsoft technical support. Your computer is sending error messages to our server. Please install AnyDesk so we can fix it", "Hello, we detected that your router has been compromised. Our technician will guide you, please download TeamViewer from {U}"],
  ["Apple Support: Your iCloud has been hacked. Call {P} to secure your account", "Apple: We've detected suspicious activity on your Apple ID. Call our support line {P} to verify"],
  ["Your refund of {MID} for the {SW} service has been approved. Connect with our agent via AnyDesk to receive it", "We accidentally refunded you {BIG} instead of {MID}. Please return the difference via gift cards"],
  ["Your internet will be disconnected today due to a security breach on your line. Call {P} to avoid suspension", "Your broadband account has been compromised. Our engineer needs remote access to fix it. Call {P}"],
  ["Hi this is Amazon tech support, your Amazon account was used to buy an iPhone. Press 1 to talk to an agent", "Your PayPal account has been charged {MID} by Geek Squad. Not you? Call {P}"],
  ["Your Windows license has expired. Renew immediately to avoid data loss: {U}", "Microsoft: Your PC license key has been blocked. Call {P} for reactivation"],
 ]},
"loan_offer_fraud": {"slots": {"U": URLS(["instant-loan-approve.top", "quickcash-kyc.click", "fastloan-24h.xyz", "credit-relief-gov.live", "personalloan-instant.icu", "loanapp-apk-download.info"]),
    "LAMT": ["$5,000", "$10,000", "£3,000", "₹5,00,000", "₹50,000", "A$8,000", "C$15,000", "$25,000", "₹2,00,000"]},
 "groups": [
  ["Congratulations! Your loan of {LAMT} has been approved with 0% interest. No credit check. Click to receive: {U}", "Pre-approved personal loan {LAMT} credited in 5 mins. No documents needed! Apply: {U}", "Dear customer you are eligible for an instant loan of {LAMT} at 1% interest. Apply now {U}"],
  ["Your loan is approved! Pay a processing fee of {MID} to receive {LAMT} in your account today", "Loan approved: {LAMT}. To release funds, pay insurance/processing fee of {MID} first", "To complete disbursement of your {LAMT} loan, please pay a refundable security deposit of {MID}"],
  ["Download our app to get instant cash {LAMT}: {U}/app.apk. Allow all permissions to verify", "Instant loan app - no CIBIL needed. Install from {U} (not on Play Store)"],
  ["Struggling with debt? Government relief program can forgive up to 70% of your debt. Call {P} now", "You qualify for the federal student loan forgiveness program. Apply {DAY} before it closes: {U}", "Your student loan has been approved for forgiveness. Confirm your FSA ID at {U}"],
  ["Bad credit? No problem! Guaranteed loan approval {LAMT}. Reply YES and send your ID & bank login", "Get cash {LAMT} today regardless of credit history. Just send a photo of your card & ID"],
  ["Your loan EMI is overdue. Pay {MID} now or we will contact your family & share your photos", "Final warning: loan recovery agent will visit your home and inform your contacts. Pay {MID} immediately"],
  ["Dear valued customer, your credit limit has been increased. Activate here: {U}", "Your credit card limit upgrade to {LAMT} is approved. Verify card details at {U}"],
  ["Business funding approved up to {LAMT}. Pay {MID} registration fee to receive your agreement", "Hi {N}, I'm a private lender. I can give you a loan {LAMT} at 2%. Just pay legal fees first"],
 ]},
}

SAFE = {
"otp_legit": {"slots": {"SVC": ["Google", "Microsoft", "WhatsApp", "Instagram", "Uber", "Amazon", "Apple", "PayPal", "Facebook", "Discord", "Revolut", "Telegram", "LinkedIn", "Airbnb", "Steam"]},
 "groups": [
  ["Your {SVC} verification code is {C}. Don't share it with anyone.", "{C} is your {SVC} verification code.", "G-{C} is your Google verification code."],
  ["Your {SVC} code: {C}. Do not share this code. {SVC} will never call you to ask for it.", "{SVC}: {C} is your security code. Never share this code with anyone, including {SVC} staff."],
  ["Use {C} to sign in to your {SVC} account. If you didn't request this, you can ignore this message.", "{C} is your login code for {SVC}. If this wasn't you, ignore this text."],
  ["Your {SVC} code is {C}. It expires in 10 minutes.", "{SVC} code: {C}. Valid for 5 minutes.", "Code {C} - use this to verify your phone number on {SVC}. Expires in 15 min."],
  ["<#> Your {SVC} code is {C}\nAbc12XyZ9", "<#> {C} is your {SVC} code. Don't share it.\nFA+9qCX9VSu"],
  ["{BANKN}: {C} is your one-time passcode to approve a payment of {SAMT} at {STORE}. Never share this code. We will never ask for it.", "{BANKN}: Your OTP for the online purchase of {SAMT} is {C}. Do not share it with anyone, even bank staff."],
  ["Your Uber code: {C4}. Reply STOP ALL to unsubscribe.", "Your Lyft code is {C4}", "Your DoorDash verification code is {C}. Reply HELP for help."],
  ["WhatsApp code {C4}-{C4}. Don't share this code with others", "Your Telegram code: {C}. Do not give this code to anyone, even if they say they are from Telegram!"],
  ["{C} is your Microsoft account security code. If you didn't request this, someone may be trying to access your account - change your password in Settings.", "Your Apple ID code is: {C}. Do not share it with anyone."],
 ]},
"delivery_legit": {"slots": {"CO": ["USPS", "Royal Mail", "Evri", "Australia Post", "Canada Post", "DHL", "FedEx", "UPS", "DPD", "Amazon", "Delhivery", "Ninja Van"]},
 "groups": [
  ["{CO}: Your parcel {T} is out for delivery today. Track it in the {CO} app.", "Your {CO} parcel is out for delivery and should arrive between 1pm and 3pm.", "Good news! Your package from {STORE} is out for delivery today."],
  ["{CO}: Your parcel was delivered at {TIME} and left in your safe place (porch). Photo available in the app.", "Delivered: your Amazon package was left at the front door. amazon.com/orders for details.", "Your parcel was delivered to your neighbour at No. 14. Thanks for choosing {CO}."],
  ["{CO}: Sorry we missed you. Your parcel is at your local Post Office and can be collected after 12pm tomorrow. Bring ID and your card.", "We tried to deliver your parcel today. It's waiting at the depot; we'll try again tomorrow, no action needed."],
  ["Your DPD parcel will be delivered today between {TIME} and 1:45pm. Your driver is Mike.", "{CO}: Your driver {N} is 5 stops away. Estimated arrival {TIME}."],
  ["Your order #{C} has shipped! Tracking number {T}. Estimated delivery {DATE}.", "Order shipped: your {STORE} order will arrive {DATE}. Track in the app."],
  ["Hey it's {N}, the parcel came for you while you were out, I've got it at mine 👍", "Your Amazon package was picked up from the locker. Thanks!", "Just got your parcel at reception, I'll bring it up later"],
  ["Your Uber Eats order is on its way! {N} will arrive in about 12 min.", "Your food is being prepared. Estimated delivery {TIME}.", "Your Deliveroo rider {N} is nearby with your order."],
  ["Your parcel {T} is ready to collect from the locker at Station Road. Code: {C}. Available for 72 hours.", "Your InPost parcel is in locker 3. Use code {C} to open it. Collect by {DATE}."],
 ]},
"bank_alert_legit": {"slots": {},
 "groups": [
  ["You spent {SAMT} at {STORE} with card ending {L}. Not you? Call the number on the back of your card.", "{BANKN}: A purchase of {SAMT} at {STORE} was made on your card ending {L}.", "{BANKN} Alert: {SAMT} card transaction at {STORE} on {DATE}. Card ending {L}."],
  ["{BANKN}: Your salary of {WAGE} has been credited to your account ending {L}.", "{BANKN}: Deposit of {WAGE} received from ACME PAYROLL into account ending {L}.", "Credited: {WAGE} to A/c XX{L} on {DATE}. Avl Bal updated. -{BANKN}"],
  ["{BANKN}: Your balance in account ending {L} is below $100. Log in to the app to view details.", "{BANKN}: Low balance alert for account ending {L}. No action needed if expected."],
  ["{BANKN}: Did you make a {SAMT} purchase at {STORE}? Reply YES or NO. We'll never ask for your PIN or password by text.", "{BANKN} Fraud Services: Did you attempt {SAMT} at {STORE} on card {L}? Reply Y if yes, N if no. Msg&data rates may apply."],
  ["{BANKN}: Your credit card statement is ready. Minimum payment {SAMT} due {DATE}. View in the app.", "{BANKN}: Reminder - your card payment is due on {DATE}. Pay via the app or online banking."],
  ["{BANKN}: You sent {SAMT} to {N}. Ref: dinner. If you didn't do this, contact us using the number on your card.", "{N} sent you {SAMT} via Zelle. The money is in your account.", "You received {SAMT} from {N} via PayID."],
  ["{BANKN}: Your new card ending {L} has been dispatched and should arrive in 5-7 days.", "{BANKN}: Your card ending {L} has been activated. You can now use it."],
  ["{BANKN}: You withdrew {SAMT} at an ATM on {DATE}. Card ending {L}.", "ATM withdrawal of {SAMT} from A/c XX{L}. If not done by you, call the number on our official website."],
  ["Rs.{C4} debited from A/c XX{L} on {DATE} via UPI to {STORE}. Not you? Report via the official app. -{BANKN}", "INR {C4}.00 credited to your a/c XX{L} by UPI ref {C}{C4}. -{BANKN}"],
 ]},
"appointment": {"slots": {"PL": ["Dr. Patel's surgery", "Bright Smile Dental", "City Physio", "the eye clinic", "Riverside Medical Centre", "Hair by Jess", "the vet", "Kwik Fit", "Apple Store Genius Bar", "the dentist"]},
 "groups": [
  ["Reminder: You have an appointment at {PL} on {DATE} at {TIME}. Reply C to confirm or R to reschedule.", "Hi {N}, this is a reminder of your appointment with {PL} on {DATE} at {TIME}. Reply YES to confirm.", "Appointment reminder: {PL}, {DATE} {TIME}. Please arrive 10 minutes early."],
  ["Your dental check-up is due. Call us on 020 7946 0{C4} or book online to schedule.", "It's been 6 months since your last visit to {PL}. Time to book your check-up!"],
  ["Your COVID/flu vaccination is booked for {DATE} at {TIME} at the local pharmacy.", "Your blood test results are ready. Please log in to the patient portal or call the surgery.", "Your prescription is ready to collect from the pharmacy."],
  ["Your car is booked in for its MOT at {PL} on {DATE} at {TIME}.", "Your vehicle service is complete and ready for pickup. Total {SAMT}, pay on collection."],
  ["Hi {N}, just confirming our call tomorrow at {TIME}. Speak then!", "Looking forward to seeing you at {TIME} for the viewing of the flat on {DATE}. - {N}, letting agent"],
  ["Reminder: Parent-teacher evening is on {DATE} at {TIME}. Please book a slot via the school app.", "School reminder: tomorrow is non-uniform day, £1 donation optional."],
  ["Your table for 2 at Luigi's on {DATE} at {TIME} is confirmed. Reply CANCEL if you can't make it.", "Your booking at Spice Garden for {DATE}, {TIME}, 4 guests is confirmed. See you soon!"],
  ["Your Genius Bar appointment is on {DATE} at {TIME}. Please back up your device beforehand.", "Hi {N}, your haircut with Jess is tomorrow at {TIME}. Reply to reschedule."],
 ]},
"receipt_legit": {"slots": {"SUB": ["Netflix", "Spotify", "Disney+", "YouTube Premium", "iCloud+", "Microsoft 365", "Amazon Prime", "Xbox Game Pass", "Duolingo", "Adobe"]},
 "groups": [
  ["Thanks for your payment of {SAMT} to {SUB}. Your subscription renews on {DATE}.", "{SUB}: Your monthly subscription of {SAMT} has been renewed. Manage it in your account settings.", "Receipt: {SUB} {SAMT} charged to card ending {L} on {DATE}."],
  ["E-ZPass: Your account was replenished with $25.00 on {DATE}. Thank you.", "Linkt: Your toll account has been topped up with A$40.00. Current balance OK.", "407 ETR: Your statement for {DATE} is ready to view in your online account. Payment will be taken automatically."],
  ["Thanks for shopping at {STORE}! Your receipt total: {SAMT}. View your e-receipt in the app.", "{STORE}: Your order #{C} of {SAMT} is confirmed. We'll text you when it ships."],
  ["Payment received: {SAMT} for your electricity bill. Thank you.", "Thanks! We've received your phone bill payment of {SAMT}.", "Your water bill payment of {SAMT} was successful. Ref {C}."],
  ["Your Uber trip receipt: {SAMT}. Thanks for riding with {N}.", "Thanks for riding! Your trip on {DATE} cost {SAMT}. Rate your driver in the app."],
  ["Refund processed: {SAMT} has been returned to your card ending {L}. It may take 3-5 business days.", "{STORE}: Your return has been received and a refund of {SAMT} is on its way."],
  ["Your {SUB} free trial ends on {DATE}. You'll be charged {SAMT} unless you cancel in Settings.", "{SUB}: Your price is changing to {SAMT}/month from {DATE}. No action needed."],
  ["Train ticket confirmed: London to Manchester, {DATE} {TIME}. Total {SAMT}. Show the barcode in the app.", "Your flight booking ref {C4}XY is confirmed. Check-in opens 24 hours before departure."],
 ]},
"family_chat": {"slots": {"M": ["Mum", "Mom", "Dad", "mum", "mom", "dad"]},
 "groups": [
  ["{M}, can you pick me up from practice at 6? 🙏", "Hey {M}, I'm at {N}'s house, will be home by 9", "{M} I'm staying late at school for the play rehearsal, back around 7"],
  ["Thanks for the money {M}, got it! Love you x", "Sent you the £20 for the petrol, thanks for the lift!", "I paid you back for the concert tickets btw, check your account"],
  ["Hi love, dinner is in the oven. Back by 8.", "Can you grab milk and bread on the way home please?", "Don't forget it's Nana's birthday Sunday, I've ordered the cake."],
  ["Happy birthday {N}! 🎉 Have the best day, see you at lunch", "Merry Christmas everyone! Can't wait to see you all tomorrow ❤️", "Happy anniversary Mum and Dad! 35 years 🥂"],
  ["Did you see the photos from the beach? I uploaded them to the family album", "Here's the link to the holiday photos: photos.google.com/share - let me know if it works", "Sending you the recipe now, it's the one from Grandma's book"],
  ["Flight landed safely ✈️ call you once I'm at the hotel", "Home safe, thanks for a lovely weekend x", "Just arrived at uni, room is tiny haha. Will FaceTime tonight"],
  ["{M} the school trip money is due Friday, it's on the parent app if you can pay it there", "{M} I need to pay for the football kit, it's {SAMT}. Can we sort it on the club website later?"],
  ["Is it ok if {N} sleeps over on Friday?", "Can we get pizza tonight? 🍕", "{M} have you seen my black hoodie?"],
  ["Hey sis, I got the new number I told you about at Christmas, the old one's being cancelled next week. Same WhatsApp", "Just letting the family group know I switched networks, my number is staying the same 👍"],
 ]},
"work_chat": {"slots": {"CO": ["Acme", "Northwind", "Brightline", "Contoso", "BlueSky Labs"]},
 "groups": [
  ["Hi {N}, thanks for applying to {CO}. Are you available for a video interview on {DATE} at {TIME}? I'll send a calendar invite.", "Hi {N}, this is {N} from the {CO} talent team. We'd love to schedule your second interview. Does {DATE} work?"],
  ["Running 10 min late to the standup, start without me", "Can you send me the latest version of the deck before the 3pm meeting?", "Meeting moved to {TIME} tomorrow, same Zoom link as usual."],
  ["Your payslip for {DATE} is available on the HR portal.", "Reminder: please submit your timesheet by Friday 5pm.", "Payroll: Your pay of {WAGE} will be deposited on {DATE}."],
  ["Hey, here's the doc we discussed: docs.google.com/document - comments welcome", "Shared the Q4 report in the team drive, let me know what you think", "Link to the Figma for the new onboarding flow is in the Slack channel"],
  ["Congrats on the promotion {N}!! 🎉 drinks Friday?", "Thanks for covering my shift yesterday, I owe you one", "Lunch at 1? The new ramen place?"],
  ["Hi {N}, your expense claim of {SAMT} has been approved and will be paid with your next salary.", "Your annual leave request for {DATE} has been approved."],
  ["Server is back up, sorry for the downtime everyone.", "Reminder: office closed on Monday for the bank holiday.", "Fire drill at 11am today, please leave via the main stairs."],
  ["Hi, it's {N} from IT. Your laptop replacement is ready to collect from the 3rd floor desk.", "IT notice: scheduled maintenance tonight 10pm-2am, email may be slow. No action needed."],
 ]},
"govt_legit": {"slots": {},
 "groups": [
  ["IRS: Your tax return has been accepted. Check refund status only at irs.gov or the IRS2Go app.", "HMRC will never ask you to pay or share personal details by text. Report suspicious messages to 7726.", "ATO: Your tax return lodgment has been received. View your notice of assessment in ATO online services via myGov."],
  ["Your passport application has been received and is being processed. Track progress on the official government website.", "Your new passport has been dispatched by secure courier.", "Your driving licence renewal has been completed. Your new licence will arrive within 3 weeks."],
  ["Emergency Alert: Severe weather warning for your area. Stay indoors and follow official guidance.", "Flood warning in effect until 6pm. Avoid low-lying roads.", "Public safety alert: heat warning tomorrow. Stay hydrated and check on vulnerable neighbours."],
  ["Your vote matters! Polling stations are open 7am to 10pm on {DATE}. Bring photo ID.", "Reminder: the deadline to register to vote is {DATE}. Register on the official electoral site."],
  ["Your council tax bill for this year is available in your online account. No action needed if you pay by direct debit.", "Bin collection is changing to Tuesdays from {DATE}. Thanks, your local council."],
  ["Your library books are due back on {DATE}. Renew online or at any branch.", "Your recycling bin replacement has been scheduled for {DATE}."],
  ["CRA: Your notice of assessment is available in My Account. The CRA will never ask for payment by gift card.", "Service Canada: your benefit payment was deposited on {DATE}."],
  ["Your court date for the parking appeal is {DATE} at {TIME}. Details are in the letter we posted to you.", "Your parking permit has been renewed and is valid until {DATE}."],
 ]},
"account_notice_legit": {"slots": {"SV": ["Netflix", "Google", "Apple", "PayPal", "Amazon", "Microsoft", "Spotify", "Instagram", "Facebook", "Dropbox"]},
 "groups": [
  ["{SV}: A new sign-in to your account from Chrome on Windows. If this was you, no action is needed. If not, open the {SV} app to secure your account.", "New login to your {SV} account from iPhone. Wasn't you? Change your password in the app."],
  ["{SV}: Your password was changed successfully. If you didn't make this change, go to Settings > Security in the official app.", "Your {SV} account email was updated. If this wasn't you, contact support through the app."],
  ["{SV}: We couldn't process your payment. To keep watching, update your payment method in the app or on our website - we'll never ask for card details by text.", "Your {SV} payment failed. Please update your card in Account Settings. We'll try again in 3 days."],
  ["Your {SV} storage is 90% full. You can manage storage in Settings.", "{SV}: You've used 80% of your storage. Upgrade or free up space anytime in Settings."],
  ["Welcome to {SV}! Your account is ready.", "Thanks for signing up for {SV}. Get started by downloading the app."],
  ["{SV}: Two-step verification has been turned on for your account.", "{SV}: A new device was added to your account. Review your devices in Settings."],
  ["Your {SV} order has been cancelled as requested. Any charges will be refunded within 5 days.", "{SV}: Your refund request has been received. We'll email you once processed."],
  ["{SV}: We've updated our Terms of Service. You can read them in the app; no action needed.", "Privacy update from {SV}: we've updated our policy. Review it anytime in Settings."],
  ["Netflix: Someone in your household signed in on a new TV. Manage devices in Account settings.", "Spotify: Your Premium Family plan member {N} has joined."],
 ]},
}


EXTRA = [
 (SCAM, "wrong_number_romance", 2, ["Hi, is this the plumber {N} recommended? My kitchen sink is leaking", "Hello, Kevin said you're selling the sofa? Is it still available?"]),
 (SCAM, "wrong_number_romance", 3, ["Morning! ☀️ Just made coffee and thought of you. How's your day going?", "Did you eat lunch yet? Don't skip meals, take care of yourself 😊"]),
 (SCAM, "otp_theft", 0, ["Hello, I sent a code to your number by accident while registering, could you send it to me please?"]),
 (SCAM, "otp_theft", 5, ["Hi, I'm interested in your listing. To avoid scammers I'll send you a verification code, please send it back to confirm you're real 🙂"]),
 (SCAM, "otp_theft", 8, ["Abeg, I sent a verification code to your line by error. Kindly send it back to me 🙏"]),
 (SAFE, "family_chat", 2, ["Leftovers in the fridge if you're hungry", "Dad's running late, start dinner without him"]),
 (SAFE, "family_chat", 4, ["Here's the video from Sam's recital 🎻 youtube.com/watch - so proud!"]),
 (SAFE, "family_chat", 5, ["Train delayed 20 mins, will text when I'm close"]),
 (SAFE, "family_chat", 8, ["New phone, same number! Finally upgraded after 5 years 😂"]),
 (SAFE, "work_chat", 3, ["Uploaded the signed contract to SharePoint, it's in the Legal folder"]),
 (SAFE, "work_chat", 6, ["Coffee machine on 2nd floor is fixed 🎉", "Parking garage closed Thursday for cleaning, use the street lot"]),
 (SAFE, "govt_legit", 0, ["IRS: We received your payment. View your account at irs.gov. The IRS does not send texts asking for personal or financial info.", "Your Self Assessment tax return has been received by HMRC. Sign in to your HMRC online account to view your calculation."]),
 (SAFE, "govt_legit", 1, ["Your Medicare card has been mailed. Allow 2-3 weeks for delivery."]),
 (SAFE, "govt_legit", 2, ["Amber Alert: missing child in your area. Check local news for details and call 911 with information."]),
]
for d, c, gi, extra in EXTRA:
    d[c]["groups"][gi].extend(extra)

scam_per = {c: 31 for c in SCAM}
for c in ["parcel_delivery", "unpaid_toll", "bank_account_alert", "account_suspended", "hi_mum_family"]:
    scam_per[c] = 32
safe_per = {c: 33 for c in SAFE}
safe_per["otp_legit"] = 36

for name, cats, label, per in [("seed_scams.jsonl", SCAM, "scam", scam_per), ("seed_hard_negatives.jsonl", SAFE, "safe", safe_per)]:
    rows = build(cats, label, per)
    with open(OUT + name, "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(name, len(rows))
