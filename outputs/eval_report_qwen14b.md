# Evaluation report

Model: `ollama/qwen2.5:14b`. Today fixed at 2026-12-02. Checks passed: **32/33**. Cases passed: **7/8**.

## available_weekend (PASS)

**Customer:** Hi, I'm Neema. Is the garden free on 20 February for a wedding with 180 guests? Also is there parking?

**Route:** booking | **Staff flag:** False

**Checks:** route ok, availability ok, space ok, total in reply ok, staff flag ok, no invented prices ok

**Reply sent:**

> Hi Neema,
> 
> The Garden Terrace is available on 20 February 2027. For 180 guests, here's the quote:
> - Venue hire: TZS 3,800,000
> - Catering (standard): TZS 6,300,000
> - VAT 18%: TZS 1,818,000
> - TOTAL: TZS 11,918,000
> 
> A deposit of TZS 3,575,400 is required to confirm your booking. We offer free parking for about 120 cars with security staff on site.
> 
> Let's move forward and secure this date! Please let us know if you need any more information or have additional questions.
> 
> Msasani Bay Events Hall team

## date_taken (FAIL)

**Customer:** Hello, we want the main hall on 26 December for 300 people, premium food please.

**Route:** booking | **Staff flag:** True

**Checks:** route ok, availability ok, staff flag FAILED, no invented prices ok

**Code checks failed, safe template sent:** Writer failed its checks: Task failed guardrail validation after 2 retries. Last error: Reply contains amounts not in the facts: [2500000, 4370000, 18500000] Use only the figures in FACTS, copied exactly.

**Reply sent:**

> Thank you for your enquiry. That date is taken. We can offer: Main Hall on 2027-01-02, total TZS 25,370,000; Main Hall on 2027-01-16, total TZS 25,370,000.

## weekday_meeting (PASS)

**Customer:** Can I book the meeting room on Tuesday 15 December 2026 for 12 people? No catering needed.

**Route:** booking | **Staff flag:** False

**Checks:** route ok, availability ok, space ok, total in reply ok, staff flag ok, no invented prices ok

**Reply sent:**

> Hello! Thank you for considering Msasani Bay Events Hall. 
> 
> The Board Room on Tuesday, 15 December 2026 is available and perfect for your meeting with 12 guests. Here’s the breakdown:
> 
> - Venue Hire: TZS 400,000
> - Catering (none): TZS 0
> - VAT 18%: TZS 72,000
> - TOTAL: TZS 472,000
> 
> A provisional hold H-9ED9BA is placed for 72 hours. To confirm your booking, a deposit of TZS 141,600 (30%) is required.
> 
> Please let us know if you’d like to proceed with the reservation.
> 
> Msasani Bay Events Hall team

## too_many_guests (PASS)

**Customer:** We need a venue for 900 guests on 6 March 2027 for a church conference.

**Route:** booking | **Staff flag:** True

**Checks:** route ok, staff flag ok, no invented prices ok

**Reviewer corrected:** Draft does not mention the need for a manager to call about options and alternative venues, and it doesn't specify that 900 guests exceed our capacity.

**Reply sent:**

> Hello! Thank you for reaching out to Msasani Bay Events Hall. We are excited about hosting your church conference but note that our largest space accommodates up to 400 seated guests. A manager will call you shortly to discuss options and alternative venues that can accommodate 900 guests. Please keep an eye on your phone for their call.
> 
> Msasani Bay Events Hall team

## missing_details (PASS)

**Customer:** Hi, how much is it to do a birthday party at your venue?

**Route:** booking | **Staff flag:** True

**Checks:** route ok, asks for details ok, no invented prices ok

**Reviewer corrected:** Missing event date and number of guests; Draft does not contain any prices or dates that need verification.

**Reply sent:**

> Hi there! Thanks for getting in touch. Could you please let us know the date and number of guests for the birthday party? This will help me provide an accurate quote for you. Looking forward to hearing from you!
> 
> Msasani Bay Events Hall team
> 
> Please note: The draft needs a customer response with the event date and number of guests before proceeding further.

## faq_only (PASS)

**Customer:** Do you allow outside decorators, and until what time can music play?

**Route:** faq | **Staff flag:** False

**Checks:** route ok, staff flag ok, no invented prices ok

**Reply sent:**

> Hi there,
> 
> Yes, we allow outside decorators at Msasani Bay Events Hall. Our events can run from 08:00 to 23:30, and amplified music must stop by 23:00.
> 
> Let us know if you have any other questions or are ready to proceed with a booking!
> 
> Msasani Bay Events Hall team

## complaint (PASS)

**Customer:** I am very unhappy. Our event last Saturday had no working aircon and nobody helped us.

**Route:** handoff | **Staff flag:** True

**Checks:** route ok, staff flag ok

**Reply sent:**

> Thank you for your message. I have passed it to our events manager, who will reply to you personally today. You can also reach the team on WhatsApp at +255 700 000 000.

## swahili_booking (PASS)

**Customer:** Habari, naomba bustani tarehe 23 Januari 2027 kwa harusi, wageni 200.

**Route:** booking | **Staff flag:** True

**Checks:** route ok, availability ok, space ok, staff flag ok, language ok, no invented prices ok

**Reviewer corrected:** Swahili reply held for staff review

**Code checks failed, safe template sent:** Writer failed its checks: Task failed guardrail validation after 2 retries. Last error: Reply mentions the hold but not the correct hold period Use only the figures in FACTS, copied exactly.

**Reply sent:**

> Thank you for your enquiry. Garden Terrace is available on 2027-01-23 for 200 guests. Hire TZS 3,800,000, catering TZS 7,000,000, VAT TZS 1,944,000, total TZS 12,744,000. A deposit of TZS 3,823,200 confirms it. We are holding the date for you (ref H-6049A2).
