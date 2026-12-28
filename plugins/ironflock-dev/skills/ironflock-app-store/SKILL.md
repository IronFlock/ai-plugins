---
name: ironflock-app-store
description: Write or improve the buyer-facing root README.md shown on an IronFlock app's store page. Use for app listing copy, a sales README, or a store hero image made from the app's development boards.
metadata:
  mcp-tools: get_dev_dashboard_image
---

# Write the app store page

Edit the app repository's root `README.md`. Read the existing page, the app's
board and the code behind its main workflow. Identify who buys the app, the
moment they need it, and what they can do differently once they have it.
Check that each promise is supported by the version the page describes.

- **Start the file with the hero image**, with no heading or text above it. It is
  the entry to the page and carries the **app name**, a **short, bold claim** in
  the buyer's own words and, where it helps, a sub-claim. Give the claim
  emotional stakes: for a packing line, “Catch the wrong box before it leaves
  the station”. Repeat the name and the claim in the alt text, for readers and
  search engines that do not see the image:
  `![LineOps: Catch the wrong box before it leaves the station. …](https://…)`
- Let the first paragraph below the hero earn trust. Say in plain text what the
  app does: the operator scans the label and the station checks it against the
  SKU. On a phone the small print of the image is hard to read, so nothing a
  buyer needs stands only there.
- Walk the reader through a recognizable situation. Show who sees the problem,
  what they do in the app, and who benefits next. Use benefit-led headings and
  concrete details from the product. Demo figures illustrate a workflow. Any
  claim about savings, accuracy or business results needs separate evidence.
- Spread further screenshots and images through the body, each beside the text
  it illustrates and with alt text of its own.
- Finish with the facts a buyer needs to decide whether the app fits, such as
  compatible equipment, integrations, where data goes, or what installation
  requires, such as a port that a person has to switch on or Public. Preserve useful existing details here or link the relevant manual.
  Keep build commands, schema inventories and SDK instructions in developer docs.

## What the page shows around the README

The README fills the wide left column of the store page. The column beside it
already shows the app's icon, name, short description, publisher, version, price
and what it contains (tables, files, UI, AI plugin). Leave these out of the
README, the price and the version above all: they change without it.

The page also lists the README's topics, taken from its headings. Use `##` for
the topics, at least two of them, and `###` below them. Keep each `##` short
enough for one line of a narrow list and clear without its context. With a hero
the README needs no `#` heading. An app without a hero starts with `#`, its name,
and the claim in bold.

## Examples

Take the storytelling from these examples and the opening from the rules above.
Use `line_ops/README.md` for the progression from a packing-line promise to a
scan, an ANDON call and a supervisor's view. `sightline/README.md` explains
why on-device camera processing matters to a plant and which counting jobs it
serves. For visual composition see `case_desk/docs/store/case-desk-hero.jpg`.
These examples live in their respective app repositories.

## Make the hero

Check the current README and the app's store assets first. Reuse a suitable,
current hero that carries the app name and the claim. Upload it if it exists only
locally. When a new hero is needed:

1. Resolve the app and its DEV project. Use the app's existing demo mode, seed
   fixture or normal app write path in that development run. Stage a coherent
   fictional scene that shows the promise in action, such as one open incident
   whose asset, history and assigned worker agree across both boards. Populate
   the time window and filters the board actually displays. Keep demo records
   out of production and keep real names, customer data and credentials out of
   public images.
2. Check which of `.ironflock/board-template.yml` and
   `.ironflock/mobile-board-template.yml` the app ships. Capture each available
   board with `get_dev_dashboard_image`, supplying `app_key`, the DEV project's
   `swarm_key`, and a `page` starting with `desktop` or `mobile`. The defaults
   are 1440 × 900 and 390 × 844 respectively. Choose the pages that best show
   the work, including a specific demo record where helpful. Check the returned
   page (the renderer can fall back to the other board) and inspect the image
   for empty, failed or pending widgets. Fix the scene before using the shot.
   The sibling `ironflock-dev-run` skill covers the cloud IDE and DEV build.
3. Save the returned images. If the MCP client displays them without exposing
   files, the authenticated REST equivalent returns the image bytes at
   `GET /v1/ironflock/apps/{app_key}/dev-dashboard/image` with the same
   `swarm_key` and `page` query parameters. A browser capture of the same
   populated DEV board also works. For an app with no board, use a verified
   product visual of the actual workflow and describe what it shows.
4. Compose the real screenshots over a gradient sampled from the app theme.
   Above them set the app name, the claim and, where it helps, a sub-claim
   explaining the action visible on screen. The [collage template](assets/hero.html) works with either board or
   both. Copy it beside the captures in a scratch directory, replace the sample
   copy and colours, set the image sources and remove any absent board's
   `img`. Render the `main` element in a browser at 1200 × 750 CSS pixels and
   2× scale. Export an optimized JPEG or PNG. Inspect the result at store
   width (about 800 pixels) and phone width (about 360) for contrast, clipped text and obscured evidence.

## Put store images in Google Cloud Storage

LineOps embeds public objects under `gs://reswarm-images/prod/`. For each new
image used in the page, use an account with permission to create objects there.
Give it an app-specific, versioned filename. For example, with `hero.jpg` in
the current directory and `slug` set to the app's URL-safe technical name:

```sh
digest=$(shasum -a 256 hero.jpg | cut -c1-12)
object="${slug}-hero-${digest}.jpg"
gcloud storage cp --if-generation-match=0 --content-type=image/jpeg \
  hero.jpg "gs://reswarm-images/prod/$object"
url="https://storage.googleapis.com/reswarm-images/prod/$object"
curl --fail --silent --show-error "$url" -o verified-hero.jpg && cmp hero.jpg verified-hero.jpg
```

Use the matching extension and MIME type for other formats. The generation
condition protects existing images. If the object already exists, the same
anonymous download and byte comparison verifies it for reuse. Embed the
verified HTTPS URL in Markdown and preview the README with images enabled.
If upload access is missing, keep the finished image with the draft, identify
the pending upload and use the public URL only after verification.
