# Makerspace Equipment Loan Requests

## Summary
Makerspace members have no simple, visible way to ask for equipment loans, and approvers have no single place to decide on them. This app gives members a request form and gives approvers a queue where they approve or reject each request with a note. Everyone can see each request's status and history. A role switcher replaces login.

## Similar initiatives
- LP-008: Annual leave request (form-workflow). This is the closest match. The plan reuses its submit, approve or reject, and status-history pattern. It differs by using a free-text tool field and a start and end date range for a loan.
- LP-007: Maintenance request tracker (fastapi-crud). The plan reuses its list and detail layout for requests. It differs because it has an approval decision with a mandatory note, not a free status edit.
- LP-012: Laptop loan register (nextjs-crud). The plan reuses the idea of tracking loans. It differs because it uses FastAPI and Firestore on the form-workflow template, with no inventory.

## Scope
1. **Submit a loan request**
   Story: As a member, I want to submit a loan request so that an approver can review it.
   - Given I am in Member view, when I submit display name, tool, start date, end date and reason, then the request is saved with status Pending and appears in the list.
   - Given any field is missing or the end date is before the start date, when I submit, then the form shows a clear error and nothing is saved.
2. **Decide on a request**
   Story: As an approver, I want to approve or reject a pending request with a note so that the member knows the outcome.
   - Given I am in Approver view and a request is Pending, when I approve or reject it with a note, then the status becomes Approved or Rejected.
   - Given I submit a decision with an empty note, when the form is processed, then it is refused with an error and the status stays Pending.
   - Given a request is already decided, when I view it, then no decision controls are offered.
3. **View requests and status**
   Story: As anyone, I want to see every request and its current status.
   - Given requests exist, when I open the list in any role, then I see display name, tool, dates and status for each.
4. **View status history**
   Story: As anyone, I want to see a request's history so that I can understand what happened.
   - Given a request has been submitted and decided, when I open its detail page, then I see entries with status, role, note and timestamp in time order.
   - Given a new request, when I open its detail page, then the history shows an initial Pending entry.
5. **Role switcher**
   Story: As a user, I want to switch between Member and Approver views without logging in.
   - Given any page, when I choose a role in the switcher, then the view changes and the choice persists in a cookie.
   - Given I am in Member view, when I try to post a decision directly, then the server refuses it with a 403.

## Out of scope
- Blocking overlapping requests for the same tool.
- Managed tool list or inventory.
- Email or SMS notifications.
- Real accounts or login.
- Storing personal or confidential data.

## Data model
**LoanRequest** (Firestore collection `loan_requests`)
- `id`: string (document id)
- `display_name`: string
- `tool`: string (free text)
- `start_date`: string (ISO date)
- `end_date`: string (ISO date)
- `reason`: string
- `status`: string (`Pending`, `Approved` or `Rejected`)
- `created_at`: timestamp

**StatusHistoryEntry** (Firestore subcollection `loan_requests/{id}/history`)
- `request_id`: string
- `status`: string
- `role`: string (`Member` or `Approver`)
- `note`: string (empty for the initial submission)
- `timestamp`: timestamp

## Pages and endpoints
| Path | Purpose | Who uses it |
|---|---|---|
| `GET /` | Request list with status, role switcher and POC banner | Everyone |
| `POST /role` | Set the role cookie (Member or Approver) and redirect | Everyone |
| `GET /requests/new` | Request form | Member |
| `POST /requests` | Validate and create a request plus its initial Pending history entry | Member |
| `GET /requests/{id}` | Request detail with status and full history; decision form for Approvers on Pending requests | Everyone |
| `POST /requests/{id}/decision` | Approve or reject with a required note; returns 403 unless the role is Approver | Approver |
| `GET /health` | Template health endpoint (unchanged) | Platform |

## External services
None

## Test plan
**Automated tests** (pytest with FastAPI TestClient and an in-memory fake store in place of Firestore; no network):
- A valid submission creates a Pending request and one history entry.
- Missing fields are rejected and nothing is saved.
- An end date before the start date is rejected.
- An Approver can approve or reject with a note. The status updates and a history entry is added with the role, note and timestamp.
- A decision with an empty note is rejected.
- A decision from the Member role returns 403.
- Deciding an already decided request is refused.
- The list and detail pages render status and history.
- The POC banner appears on every page.
- `/health` returns 200.

**Manual UAT checklist (staging)**
- [ ] The banner is visible on the list, form and detail pages.
- [ ] As a Member, I submit a valid request and see it as Pending.
- [ ] I submit with a blank field and see an error.
- [ ] I submit with an end date before the start date and see an error.
- [ ] I switch to Approver and see the Pending request.
- [ ] I try to decide without a note and am refused.
- [ ] I approve one request and reject another, each with a note.
- [ ] Both statuses update in the list.
- [ ] The history shows the decision, note and timestamp.
- [ ] I switch back to Member and see no decision controls.

## Risks and guardrails
- There is no real authentication. The role switcher is a convenience, not security, so the POC banner must say so.
- Do not collect personal or confidential data. The display name is a free-text nickname, and the form should say so.
- The app makes no outbound calls, so there are no API keys, email or payments.
- Escape all user text on render, because Jinja autoescape must stay on.
- Check the status transition on the server, so only Pending can move to Approved or Rejected.
- Keep the banner, health endpoint, Dockerfile and CI files unchanged.
- Overlapping loans are allowed by design.

## Builder instructions
1. Read the template README and rules. Identify the existing routes, templates, Firestore access module and test setup.
2. Add models in the template's models module: `LoanRequestIn` (validates non-empty fields, ISO dates and `end_date >= start_date`) and `DecisionIn` (decision plus a non-empty note).
3. Extend the store module with `create_request` (writes the request and the initial Pending history entry), `list_requests`, `get_request`, `list_history` and `decide` (checks the request is Pending, updates the status and appends a history entry). Use the template's fake or in-memory store for tests.
4. Add a role dependency that reads the `role` cookie, defaults to Member, and accepts only Member or Approver. Add `POST /role`.
5. Implement the routes in the Pages and endpoints table. Return 403 for decisions when the role is not Approver. Return 404 for unknown ids and 400 or 422 for validation errors, re-rendering the form with messages.
6. Build the Jinja templates on the template's base layout, which keeps the POC banner. Add the role switcher to the nav, the list page, the form page, and the detail page with the history table and the Approver-only decision form.
7. Write the pytest tests listed in the test plan.
8. Run the tests and fix any failures.
9. Update the README with a short description of the app and its role-switcher caveat.
10. Do not modify the banner, `/health`, the Dockerfile or the CI files.
