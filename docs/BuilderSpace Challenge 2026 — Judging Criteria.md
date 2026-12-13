# BuilderSpace Challenge 2026 - Judging Criteria and RationSmart Status

The criteria below are retained from the challenge brief in this repository. The status notes describe current code only; they are not a score prediction and do not claim live demo verification.

## Main judging rubric (100 marks)

| Category | Evaluation focus | Marks |
| --- | --- | ---: |
| Problem Understanding, Solution and Innovation | Problem clarity, relevance, effectiveness, originality, innovation | 20 |
| Functionality, Technical Implementation and Google Ecosystem Integration | Working features, architecture, code quality, API/database integration, reliability, technical complexity, meaningful Google technology use | 35 |
| Event-Day Challenge Implementation | Event-day requirements, technical deliverables, Google developer tools, implementation evidence | 15 |
| UI/UX and User Experience | Visual consistency, navigation, accessibility, usability, product experience | 15 |
| Demo Video and Real-World Potential | Working demonstration, key features, applicability, scalability, future potential | 15 |
| **Total** |  | **100** |

## Evaluation guidelines from the challenge brief

- **Problem and solution:** explain the problem, its real-world importance, how the product addresses it, and what is original.
- **Technical implementation:** demonstrate working features, architecture, code quality, APIs/data integration, error handling, and reliability. The brief lists Gemini, Firebase, Google Cloud, Gemma, Google Maps Platform, and BigQuery as examples of Google technologies.
- **Event-day work:** implement the announced event-day challenge and show evidence of the deliverables.
- **UI/UX:** demonstrate navigation, consistency, usability, and accessibility.
- **Demo and potential:** show the working product and explain practical use and future development.
- Teams must follow event deadlines, submit deliverables on time, and demonstrate actual product use of any claimed technologies.

## RationSmart implementation status

- Core product features are implemented in this repository: meal planning, deterministic grocery estimates, pantry and dietary handling, retailer comparison, Geoapify place discovery, and optional Groq integration.
- The frontend has mobile-oriented layout and accessible form/status patterns. A full assistive-technology and physical-device audit is not asserted here.
- Current code uses Groq for AI and Geoapify for geocoding/POIs. A Google Maps URL is emitted as a place link; this is not Google Maps Platform integration. Gemini, Firebase, Google Cloud, Gemma, and BigQuery are not connected in the current runtime.
- No event-day challenge specification is included in this repository, so event-day completion cannot be assessed here.
- Live retailer prices, shop inventory, actual checkout, and a verified deployment are not part of the current implementation evidence.

This judging brief is a competition document, not a product requirement that changes the RationSmart MVP scope. For current implementation detail see [the source of truth](source_of_truth.md).