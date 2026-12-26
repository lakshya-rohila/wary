# Labeling guide

Wary has three labels. When you add or fix data, use these rules so everyone labels the same way.

| Label | One-line test | Examples |
|---|---|---|
| `scam` | **Does it try to take money, data, codes or access from you through a lie?** | Fake parcel fee, "Hi Mum, new number, send money", fake bank alert with a link, "read me the code we just sent", fake prize, task-job scam, crypto "mentor" |
| `spam` | **Is it unwanted marketing from a real business, with no lie meant to cheat you?** | Store sales, newsletters, "Reply STOP to opt out" promos, premium chat-line adverts that state their price |
| `safe` | **Normal message, or a genuine notification.** | Chat with friends, real OTP codes, real bank transaction alerts, delivery updates without a fee, appointment reminders |

## Edge cases

| Message | Label | Why |
|---|---|---|
| Real OTP: "Your code is 123456. Don't share it." | `safe` | Genuine notification, asks for nothing. |
| "We sent you a code by mistake, please send it back" | `scam` | Classic account-takeover trick. |
| Bank alert: "Did you spend $40 at Target? Reply YES/NO" | `safe` | Real banks do this. Nothing to click, no code to share. |
| Same alert with a link to "secure-bank-verify.click" | `scam` | Lookalike link. |
| "You won £1000! Call 0906… to claim" (premium-rate) | `scam` | The "prize" is bait for a costly call. |
| "Win a car! Enter at our store, T&Cs apply" from a real brand | `spam` | Real promotion, no deceit. |
| "Hi, is this Sarah? We met at the conference" (from a stranger) | `scam` | Typical wrong-number romance/investment opener. Hard for a model because the text itself looks harmless. Keep the label and know that recall here is low. |
| "Hi Mum, new phone, save this number" with no request | `safe` if it's truly benign; `scam` if it builds toward a money request | Label what is written, not a guess about what comes next. When unsure, leave it out. |
| Loan offer from a licensed lender with STOP option | `spam` | Marketing. |
| "Guaranteed loan, no credit check, pay $50 fee first" | `scam` | Upfront fee fraud. |

## Rules of thumb

1. **Label the text, not the sender.** Wary only sees the words.
2. **Upfront fee, code request, credential request or lookalike link → `scam`.**
3. **If you can't decide between spam and scam, choose `scam`** only if acting on the message would cost the reader money or data. Otherwise `spam`.
4. **If you can't decide at all, don't add the example.** A smaller clean dataset beats a larger noisy one.
5. **Never add real personal data.** Replace names, numbers, account numbers and real links with placeholders (see [CONTRIBUTING.md](../CONTRIBUTING.md)).

## Data format

One JSON object per line (`.jsonl`):

```json
{"text": "Your parcel is held, pay £1.45 at royalmail-fee.top", "label": "scam", "category": "parcel_delivery", "source": "community", "group": "parcel_delivery_42"}
```

- `category`: a slug such as `parcel_delivery`, `otp_legit`, `bank_alert_legit` (see `training/synth/` for the list).
- `group`: a template-family id. Near-identical variants share a group, so evaluation can hold out whole families.
