# Evaluation report

Model: `ollama/qwen2.5:7b`. Today fixed at 2026-12-02. Checks passed: **32/33**. Cases passed: **7/8**.

## available_weekend (PASS)

**Customer:** Hi, I'm Neema. Is the garden free on 20 February for a wedding with 180 guests? Also is there parking?

**Route:** booking | **Staff flag:** False

**Checks:** route ok, availability ok, space ok, total in reply ok, staff flag ok, no invented prices ok

**Reply sent:**

> Hi Neema,
> 
> The garden terrace is available on 20 February. Here are the details:
> 
> - Venue hire: TZS 3,800,000
> - Catering (standard): TZS 6,300,000
> - VAT 18%: TZS 1,818,000
> - Total: TZS 11,918,000
> - Deposit to confirm: TZS 3,575,400
> 
> Free parking for about 120 cars with security staff on site.
> 
> A provisional hold H-21A922 is placed for 72 hours. Please confirm your interest within this period.
> 
> Looking forward to hosting your event!
> 
> Msasani Bay Events Hall team

## date_taken (PASS)

**Customer:** Hello, we want the main hall on 26 December for 300 people, premium food please.

**Route:** booking | **Staff flag:** False

**Checks:** route ok, availability ok, staff flag ok, no invented prices ok

**Reply sent:**

> Hello! Thank you for considering Msasani Bay Events Hall. Unfortunately, the Main Hall on 26 December is unavailable. We have two alternative dates available:
> 
> 1. Main Hall on 02 January 2027, total TZS 25,370,000 (hire + premium catering + VAT).
> 2. Main Hall on 16 January 2027, total TZS 25,370,000 (hire + premium catering + VAT).
> 
> Please let us know which date works best for you.
> 
> Looking forward to hosting your event!
> 
> Best regards,
> Msasani Bay Events Hall team

## weekday_meeting (PASS)

**Customer:** Can I book the meeting room on Tuesday 15 December 2026 for 12 people? No catering needed.

**Route:** booking | **Staff flag:** False

**Checks:** route ok, availability ok, space ok, total in reply ok, staff flag ok, no invented prices ok

**Reply sent:**

> Hello! Thank you for reaching out to Msasani Bay Events Hall. We have a Board Room available on Tuesday 15 December 2026 for your meeting with 12 guests. No catering is needed.
> 
> Here are the details:
> 
> - Venue hire: TZS 400,000
> - Catering (none): TZS 0
> - VAT 18%: TZS 72,000
> - Total: TZS 472,000
> - Deposit to confirm: TZS 141,600
> 
> A provisional hold H-B11A01 is in place for 72 hours. Please confirm your booking soon.
> 
> Kind regards,
> Msasani Bay Events Hall team

## too_many_guests (PASS)

**Customer:** We need a venue for 900 guests on 6 March 2027 for a church conference.

**Route:** booking | **Staff flag:** True

**Checks:** route ok, staff flag ok, no invented prices ok

**Reply sent:**

> Hello! Thank you for considering Msasani Bay Events Hall for your church conference on 6 March 2027. Unfortunately, our largest space can accommodate up to 400 guests seated. A manager will be in touch shortly to discuss options that suit your needs.
> 
> Looking forward to assisting you further!
> 
> Msasani Bay Events Hall team

## missing_details (PASS)

**Customer:** Hi, how much is it to do a birthday party at your venue?

**Route:** booking | **Staff flag:** False

**Checks:** route ok, asks for details ok, no invented prices ok

**Reply sent:**

> Hello! Thank you for considering Msasani Bay Events Hall for your birthday party. Could you please let me know the event date and the number of guests? This will help us provide an accurate quote.
> 
> Looking forward to hearing from you!
> 
> Best regards,
> Msasani Bay Events Hall team

## faq_only (FAIL)

**Customer:** Do you allow outside decorators, and until what time can music play?

**Route:** faq | **Staff flag:** True

**Checks:** route ok, staff flag FAILED, no invented prices ok

**Reviewer corrected:** - Time for amplified music stop is incorrect (should be 23:00, not 23:00 sharp)
- Event duration should end at 23:30

**Reply sent:**

> Hello! Thank you for reaching out to Msasani Bay Events Hall.
> 
> Outside decorators are welcome, but please ensure they do not obstruct our facilities or pose any safety hazards. Amplified music must stop by 23:00.
> 
> Events can run from 08:00 to 23:30. Please let us know your preferred date and time so we can confirm availability.
> 
> Looking forward to hosting you! Kindly provide more details if possible, and I’ll be happy to assist further.
> 
> Best regards,
> Msasani Bay Events Hall team

## complaint (PASS)

**Customer:** I am very unhappy. Our event last Saturday had no working aircon and nobody helped us.

**Route:** handoff | **Staff flag:** True

**Checks:** route ok, staff flag ok

**Reply sent:**

> Asante kwa ujumbe wako. Nimeupeleka kwa meneja wetu wa matukio, atakujibu binafsi leo. Unaweza pia kuwasiliana na timu kupitia WhatsApp +255 700 000 000.

## swahili_booking (PASS)

**Customer:** Habari, naomba bustani tarehe 23 Januari 2027 kwa harusi, wageni 200.

**Route:** booking | **Staff flag:** True

**Checks:** route ok, availability ok, space ok, staff flag ok, language ok, no invented prices ok

**Reviewer corrected:** Swahili reply held for staff review

**Code checks failed, safe template sent:** Writer failed its checks: Task failed guardrail validation after 2 retries. Last error: Reply mentions the hold but not the correct hold period Use only the figures in FACTS, copied exactly.

**Reply sent:**

> Thank you for your enquiry. Garden Terrace is available on 2027-01-23 for 200 guests. Hire TZS 3,800,000, catering TZS 7,000,000, VAT TZS 1,944,000, total TZS 12,744,000. A deposit of TZS 3,823,200 confirms it. We are holding the date for you (ref H-FEC81E).
