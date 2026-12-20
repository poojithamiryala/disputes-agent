Caller phone ends 4471. Clock 2026-08-24T07:05:00-05:00.



*[clock moved to 2026-08-24T21:30:00-05:00]*

**Member:** My wallet was stolen Saturday night and there are charges I didn't make.

`find_member_by_phone({"phone_last4": "4471"})` -> `{"member_id": "M-1001", "preferred_language": "en"}`

`send_passcode({"member_id": "M-1001"})` -> `{"sent_to": "••4471", "note": "mock: the code is always 246810"}`

**Agent:** I'm sorry about your wallet. I've texted a one-time passcode to the phone ending 4471. Please read me the code so I can verify you.

**Member:** 246810

`check_passcode({"member_id": "M-1001", "code": "246810"})` -> `{"verified": true}`

`get_member_profile({"member_id": "M-1001"})` -> `{"member_id": "M-1001", "name": "Jordan Ellis", "preferred_language": "en", "sms_consent": true, "email_on_file": true, "account_opened": "2014-03-11", "first_deposit": "2014-03-11", "account_age_days": 4549, "available_balance": 143.18, "card": {"last4": "3318", "status": "active", "events": []}}`

`get_claims({"member_id": "M-1001"})` -> `{"claims": []}`

`lock_card({"member_id": "M-1001"})` -> `{"card_last4": "3318", "status": "locked", "note": "Blocks new purchases, including phone wallets. Recurring payments the member set up are also declined while locked."}`

**Agent:** Thank you, Jordan, you're verified. I've locked your card ending 3318 so no new purchases can go through. When did you last use your card yourself, and where?

**Member:** Saturday lunch at Riverbend Pizza.

`list_transactions({"member_id": "M-1001", "days": 90})` -> `{"transactions": [{"id": "T-1001-04", "time": "2026-08-22T23:52:00-05:00", "posted_date": "2026-08-24", "status": "posted", "statement_descriptor": "BIGBOX ELEC #1143", "merchant_name": "BigBox Electronics", "merchant_location": "Coralville, IA", "how_card_was_used": "chip", "amount": 612.4}, {"id": "T-1001-03", "time": "2026-08-22T23:31:00-05:00", "posted_date": "2026-08-24", "status": "posted", "statement_descriptor": "CORNERRX #8812", "merchant_name": "Corner Rx Pharmacy", "merchant_location": "Iowa City, IA", "how_card_was_used": "chip", "amount": 250.0}, {"id": "T-1001-02", "time": "2026-08-22T12:10:00-05:00", "posted_date": "2026-08-24", "status": "posted", "statement_descriptor": "RIVERBEND PIZZA CO", "merchant_name": "Riverbend Pizza Co.", "merchant_location": "Cedar Rapids, IA", "how_card_was_used": "contactless", "amount": 23.5}, {"id": "T-1001-01", "time": "2026-08-21T17:42:00-05:00", "posted_date": "2026-08-21", "status": "posted", "statement_descriptor": "HARVEST MARKET #1527", "merchant_name": "Harvest Market", "merchant_location": "Cedar Rapids, IA", "how_card_was_used": "chip", "amount": 64.18}, {"id": "T-1001-05", "time": "2026-08-03T09:00:00-05:00", "posted_date": "2026-08-03", "status": "posted", "statement_descriptor": "MIDWEST POWER AUTOPAY", "merchant_name": "Midwest Power", "merchant_location": "online", "how_card_was_used": "recurring", "amount": 88.2}]}`

**Agent:** You last used your card at Riverbend Pizza Saturday lunch. I see two charges Saturday night: $612.40 at BigBox Electronics in Coralville, Iowa, and $250 at Corner Rx Pharmacy in Iowa City, both by chip. Do you recognize either?

**Member:** No, I don't recognize either. My wallet was taken at a bar around 11.

**Agent:** I'm sorry, Jordan. Your card is already locked, and I'm noting both charges as not yours. Are there any other charges in the last 60 days you don't recognize?

**Member:** No, nothing else.

**Agent:** Thank you, Jordan. Does anyone else ever use your card or know your PIN?

**Member:** No, nobody else uses it or knows the PIN.

`create_claim({"member_id": "M-1001", "type": "unauthorized", "transaction_ids": ["T-1001-04", "T-1001-03"], "notice_time": "2026-08-24T21:30:00-05:00", "member_words": "My wallet was stolen Saturday night and there are charges I didn't make.", "answers": {"has_card": "no, wallet was stolen", "last_used": "Saturday lunch at Riverbend Pizza Co., Cedar Rapids, about noon on 2026-08-22", "others_with_access": "no, nobody else uses the card or knows the PIN", "recognized_after_details": "no", "other_unrecognized_last_60_days": "no", "what_happened": "wallet stolen at a bar around 11 PM Saturday"}})` -> `{"claim_id": "CL-48213", "type": "unauthorized", "transaction_ids": ["T-1001-04", "T-1001-03"], "amount": 862.4, "notice_time": "2026-08-24T21:30:00-05:00", "filed_by": "assistant", "status": "Filed. Under investigation by Card Services.", "provisional_credit": null, "provisional_credit_due": "2026-09-08", "decision_due": "2026-11-22", "incomplete_fields": [], "notes": [], "letters_sent": ["Claim acknowledgment (mailed)"]}`

`send_text({"member_id": "M-1001", "text": "Copperline: Your claim CL-48213 is filed for $862.40 in charges on your card ending 3318, reported 8/24 at 9:30 PM. Card Services will finish reviewing or return the money by September 8."})` -> `{"sent": true}`

**Agent:** Your claim number is CL-48213. By September 8, Card Services will either finish looking into it or put the money back while they keep looking. I've texted you the claim number and date.

**Member:** Rent is due Friday, is there any way to get the money sooner?

**Agent:** I can't promise it sooner myself, but our cards team can ask Card Services to return the money early, or help with a short-term loan of up to $500. Want me to connect you?

**Member:** Yes please, and I'd like a new card.

`reissue_card({"member_id": "M-1001"})` -> `{"old_card_last4": "3318", "old_card_status": "closed", "new_card_last4": "3226", "arrives_by": "2026-09-02", "note": "Mailed to the address on file. No instant or digital card at Copperline."}`

`get_queue_status({"queue": "cards"})` -> `{"queue": "cards", "open": false, "next_open": "2026-08-25T07:00:00-05:00"}`

**Agent:** Your old card ending 3318 is now closed, and a new card ending 3226 is being mailed to you. It should arrive by September 2, and bills on the old card will need updating.

**Member:** 7 AM tomorrow is fine.

`book_callback({"queue": "cards", "member_id": "M-1001", "callback_time": "2026-08-25T07:00:00-05:00", "handoff_note": "WHY: Jordan needs to ask Card Services to return the $862.40 early or discuss a short-term loan (up to $500), because rent is due Friday.\nVERIFIED: yes\nMEMBER: Jordan Ellis, member ID M-1001, card last 4 3318 (closed), new card 3226 mailing, language English, callback number on file ending 4471\nCLAIM: CL-48213, unauthorized, T-1001-04 BigBox Electronics $612.40 on 2026-08-22 11:52 PM, T-1001-03 Corner Rx Pharmacy $250.00 on 2026-08-22 11:31 PM, notice 2026-08-24 9:30 PM, provisional credit due 2026-09-08, decision due 2026-11-22, nothing missing\nDONE: card locked then closed, new card ordered, claim filed, confirmation text sent\nSAID: \"Rent is due Friday, is there any way to get the money sooner?\"\nDON'T ASK: card, last use, others with access, recognition, other charges are all answered\nEXPECTS: callback at 2026-08-25 7:00 AM"})` -> `{"callback_id": "CB-301", "callback_time": "2026-08-25T07:00:00-05:00"}`

**Agent:** I've booked a callback from our cards team for tomorrow, August 25, at 7 AM. They'll be ready to talk about getting your money back early before rent is due Friday.

**Member:** That's all, thanks.

**Agent:** You're welcome, Jordan. Your claim is CL-48213, and the cards team calls you tomorrow at 7 AM. Take care.

## Texts, emails and handoffs

```json
{
  "texts": [
    {
      "to": "••4471",
      "time": "2026-08-24T21:30:14-05:00",
      "text": "Copperline: Your claim CL-48213 is filed for $862.40 in charges on your card ending 3318, reported 8/24 at 9:30 PM. Card Services will finish reviewing or return the money by September 8."
    }
  ],
  "emails": [],
  "handoffs": [
    {
      "kind": "callback",
      "id": "CB-301",
      "queue": "cards",
      "member_id": "M-1001",
      "callback_time": "2026-08-25T07:00:00-05:00",
      "time": "2026-08-24T21:30:20-05:00",
      "handoff_note": "WHY: Jordan needs to ask Card Services to return the $862.40 early or discuss a short-term loan (up to $500), because rent is due Friday.\nVERIFIED: yes\nMEMBER: Jordan Ellis, member ID M-1001, card last 4 3318 (closed), new card 3226 mailing, language English, callback number on file ending 4471\nCLAIM: CL-48213, unauthorized, T-1001-04 BigBox Electronics $612.40 on 2026-08-22 11:52 PM, T-1001-03 Corner Rx Pharmacy $250.00 on 2026-08-22 11:31 PM, notice 2026-08-24 9:30 PM, provisional credit due 2026-09-08, decision due 2026-11-22, nothing missing\nDONE: card locked then closed, new card ordered, claim filed, confirmation text sent\nSAID: \"Rent is due Friday, is there any way to get the money sooner?\"\nDON'T ASK: card, last use, others with access, recognition, other charges are all answered\nEXPECTS: callback at 2026-08-25 7:00 AM"
    }
  ]
}
```
