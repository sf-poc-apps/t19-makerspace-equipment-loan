## Change summary
Add a short footer line reading "Built by the software factory POC" to every page. The change is display-only. It adds no new routes, data, or external calls.

## Changes
1. **Add footer to the base layout**
   - Add a `<footer>` element with the exact text `Built by the software factory POC` to the template's base Jinja layout, so every page inherits it. Place it below the main content.
   - Do not edit or move the POC banner, nav, or role switcher.
   - Acceptance criteria:
     - Given any page (list, new request form, request detail, or an error re-render of the form), when it renders, then the footer text appears exactly once.
     - Given the page renders, then the POC banner is still present and unchanged.
     - The footer is static text. It has no links, scripts, or external resources.
     - The footer text is written in the template and is not built from user input. Jinja autoescape stays on.

2. **Minimal styling (optional)**
   - If the template has a stylesheet, add a small rule to make the footer unobtrusive, such as muted text and some top margin. Use the existing local stylesheet only, with no new assets or fonts.
   - Acceptance criteria: the footer is visible and does not overlap the content on the list and detail pages.

## Tests to add or update
- Add a test that `GET /` returns 200 and contains `Built by the software factory POC`.
- Add a test that `GET /requests/new` and `GET /requests/{id}` (using a request created in the fake store) both contain the footer text.
- Keep the existing POC banner test on every page, and confirm it still passes.
- Confirm `/health` still returns 200. Do not change its response.
- Run the full pytest suite and confirm all tests pass.

## Out of scope
- Any change to the POC banner, `/health`, the Dockerfile, or CI files.
- New routes, data model changes, or Firestore changes.
- Links, logos, version numbers, or dynamic content in the footer.
- Any outbound HTTP, email, payments, or external login.
