# AI search: plan for more enquiries

Status: **Written on 8 December 2026. Part 1 is built.** Part 2 needs you
(about 1 hour). Parts 3 to 6 follow. The decisions are in section 11.

This plan is about ChatGPT, Copilot, Google's AI answers, Gemini, Perplexity
and Claude. It adds to [`MARKETING_SITE_PLAN.md`](MARKETING_SITE_PLAN.md)
(search engines) and [`MARKETING_LISTINGS.md`](MARKETING_LISTINGS.md) (other
sites).

## 1. The short answer

An AI assistant has no ranking list of its own. It does a web search, reads
the pages that it finds, and writes its answer from them. It names the
products that those pages name clearly and often.

So 3 things decide if an AI assistant names Cgate:

1. **Cgate is in the index that the assistant searches.** ChatGPT and
   Copilot use Bing. Google's AI answers use Google. Perplexity has its own
   index. Claude uses Brave, by most sources.
2. **Cgate's pages answer the questions that buyers ask,** with short, clear
   facts.
3. **Other sites that AI assistants trust name Cgate:** Capterra, the Xero
   App Store, YouTube, equestrian magazines and forums.

Today, item 1 is done for Google only. Item 2 is done in part. Item 3 is
not started. Two other UK products already show in these answers. They are
on Capterra. Cgate is not.

## 2. How each AI assistant finds pages

| AI assistant | Where it searches | Cgate on 8 December 2026 |
|---|---|---|
| ChatGPT search | Bing's index, and OpenAI's own crawler (OAI-SearchBot) | Not in Bing. OAI-SearchBot read `robots.txt` on 7 December. |
| Microsoft Copilot | Bing | Not in Bing. |
| Google AI Overviews, AI Mode and Gemini | Google | In Google: 9 pages read, 0 errors. |
| Perplexity | Its own index (PerplexityBot) | Allowed. No visit yet. |
| Claude | Brave Search (most sources), and its own crawler (Claude-SearchBot) | Not known. Brave has no webmaster tools. It has a form to submit a site. |
| DuckDuckGo, Ecosia and Yahoo | Mostly Bing | Not in Bing. |

The sources do not agree about ChatGPT and Claude. Check this table each
year.

## 3. What we found (8 December 2026)

**Good:**

- Every AI crawler can read every public page. The server sends the full
  text, so a crawler does not need to run JavaScript. No firewall stops a
  crawler. `robots.txt` lets all of them in (decision D8). Since 18 December 2026 it also names each AI crawler (search.AI_CRAWLERS), because Gemini took the site as closed to it.
- Google has all 9 public pages.
- Each page has one subject, a title, a description, and questions with
  answers.
- The facts are the same on every page and in the listings: the price per
  horse, the 2-month trial, 1 month's notice, Xero.

**Gaps:**

1. **Bing does not have the site.** So ChatGPT search and Copilot probably
   cannot find Cgate. This is the largest gap, and the quickest to close
   (part 2.1).
2. **No other site names Cgate.** A search for "livery yard management
   software UK" gives mostly Capterra pages for other products: LIVERYLive
   (Xero and QuickBooks), Horsepower (Xero) and some others. AI assistants
   take their answers from pages like these.
3. **No reviews.** For software, ChatGPT cites review sites and "best X"
   lists often.
4. **Few pages.** The site has 9 pages. An AI assistant cites a page only
   when that page answers the question that it was asked.
5. **No measurement of AI visits.** Part 1 fixes this.

**Crawler visits** in the Web service's access log (7 and 8 December):
Googlebot 17, OAI-SearchBot 1 (`robots.txt`), no other AI crawler. This is
normal for a new site.

## 4. Part 1: built now (Claude)

| # | What | Why |
|---|---|---|
| 1.1 | A chart on the PostHog dashboard "Website (c-gate.app)": **Visits from AI assistants** | It counts the visits that ChatGPT, Perplexity, Copilot, Gemini, Claude and others send, by the referring site or the `utm_source` tag. An AI answer in Google or Bing shows as google.com or bing.com, so it is not in this chart. |
| 1.2 | **"How did you find Cgate?"** on the Contact form | Optional. 8 answers, one of them "An AI assistant". Many AI visits come with no referring site, so the visitor's own answer is the best count. The answer goes in the enquiry, the team email and the admin. The admin shows a count for each answer. The answer does not go to PostHog. The privacy policy and the adviser pack say that the form asks it. |
| 1.3 | **Question data** (`FAQPage`) on Pricing and the 2 search pages, and **video data** on the 2 search pages | Bing reads this data, and Bing's index feeds Copilot and ChatGPT. The words are the same as on the page. |
| 1.4 | **What Cgate is**, in the `Organization` data on Home | "Yard management software for UK livery, racing, polo and stud yards, with a link to Xero." It tells an AI assistant what "Cgate" is. |
| 1.5 | **IndexNow**: the key file at `https://c-gate.app/<key>.txt` (`INDEXNOW_KEY` on the Railway Web service), and the 9 public pages sent to IndexNow | IndexNow gives the pages to Bing, Yandex, Seznam and Naver at once, with no Bing account. Send the list again after a page changes (below). |

**Not done, and why:**

- **`llms.txt`.** AI search tools do not read it. Ahrefs found that 97% of
  these files get no requests. Google says that Search does not use them.
  Add one only if this changes.
- **`SoftwareApplication` data.** Google wants reviews in it. Add it when
  Cgate has real reviews.

**Send the pages to IndexNow again** after a public page changes, or after
a new page is added. Claude does this. The key is the value of
`INDEXNOW_KEY`:

```bash
curl -s -X POST https://api.indexnow.org/indexnow -H 'Content-Type: application/json' -d '{"host": "c-gate.app", "key": "<key>", "keyLocation": "https://c-gate.app/<key>.txt", "urlList": ["https://c-gate.app/", "https://c-gate.app/pricing/"]}'
```

## 5. Part 2: you, this month (about 2 hours)

Do these in order.

| # | What | Time | Why |
|---|---|---|---|
| 2.1 | **Done (8 December 2026).** **Bing Webmaster Tools:** "Import from Google Search Console" ([`GO_LIVE_CHECKLIST.md`](GO_LIVE_CHECKLIST.md) 8.4). | 5 min | IndexNow (1.5) already gives Bing the pages. The import adds Bing's **AI Performance** report: how often Copilot cites Cgate, and for which questions. Only you can do it: it needs your Bing sign-in. |
| 2.2 | **Done (8 December 2026).** **Brave:** open `https://search.brave.com/submit-url`, enter `https://c-gate.app`, and send. | 2 min | Claude's web search uses Brave, by most sources. The form has a check for a human, so Claude cannot send it. |
| 2.3 | **Capterra:** make the free listing. The same account lists Cgate on GetApp and Software Advice. The link and the text are in [`MARKETING_LISTINGS.md`](MARKETING_LISTINGS.md), section 7. | 30 min | The other UK products are on Capterra, and AI assistants cite it. The account must be yours. |
| 2.4 | **Reviews:** after 2.3, send each of your yards the email in [`MARKETING_LISTINGS.md`](MARKETING_LISTINGS.md), section 9. | 15 min | A listing with reviews shows higher, on Capterra and in AI answers. Ask every yard, not only the happy ones. Claude can put the emails in your drafts when you have the review link. |
| 2.5 | **G2:** make the free profile (link in section 7 of the listings guide). | 20 min | The same reason. G2 is smaller in the UK. |
| 2.6 | **YouTube:** make a channel named Cgate, and upload the 7 films in YouTube Studio. Claude made one download with the films, their captions, and the title and description of each (the text is also in [`MARKETING_LISTINGS.md`](MARKETING_LISTINGS.md), section 7). | 20 min | One study found that YouTube is the site that Google's AI Overviews cite most. Claude cannot do it: only you can make a channel, and an upload through the API failed (8 December 2026: the shared allowance of Google's OAuth Playground was used up). |

## 6. Part 3: new pages (Claude writes, you check the facts)

An AI assistant cites the page that answers the question best. These pages
answer what a yard owner asks before they buy. In order:

| # | Page | The question that it answers |
|---|---|---|
| 3.1 | **Built (8 December 2026):** [`/how-to-choose-livery-yard-software/`](https://c-gate.app/how-to-choose-livery-yard-software/). How to choose livery yard software | What must livery yard software do? A check list: horses, owners, health records, invoices, Xero, staff, the price, trial, moving the data in. It also says when Cgate is not the right choice. |
| 3.2 | **Built (8 December 2026):** [`/livery-yard-spreadsheet/`](https://c-gate.app/livery-yard-spreadsheet/). Cgate or a spreadsheet? | Do I need software, or is my spreadsheet enough? |
| 3.3 | **Built (9 December 2026):** [`/about/`](https://c-gate.app/about/), the story. **Still waiting for your facts (A2):** the company name and where you are. About Cgate | Who makes Cgate, where, and how to get in touch (decision A2). Buyers and AI assistants trust a product with a real company behind it. |
| 3.4 | **Not yet (A1, 8 December 2026).** Livery yard software compared | Which livery yard software is best in the UK? A fair, dated table of Cgate and the other products, with facts from their own sites. For software, AI assistants cite this type of page most. |
| 3.5 | More pages, from data | The questions in Bing's AI Performance report, in Search Console, and the answers to "How did you find Cgate?". After 4 to 6 weeks of data. |

Each search page and guide shows "Checked on" and a date. Change `_CHECKED`
in `marketing/content.py` when a fact on a page changes. After a new page
goes live, Claude sends it to IndexNow (part 1.5).

**Rules for every page.** They help people and AI assistants:

- Answer the question in the first 2 sentences.
- Give facts with numbers: Basic £1.25 and Pro £1.75 per horse a month, a
  2-month trial, 1 month's notice.
- Use one heading for each question, in the words that a buyer uses.
- Show the date of the last change. Change the date when a fact changes.
- Use the same facts as the listings ([`MARKETING_LISTINGS.md`](MARKETING_LISTINGS.md), section 1).
- Make no claim that is not true today: say Xero, not QuickBooks; say
  Training and Breeding are "coming".
- Write each page for a person first. Do not make pages only for AI.

## 7. Part 4: other sites (you; Claude writes the words)

Start after part 2. In order of value:

| # | Where | What | Notes |
|---|---|---|---|
| 4.1 | Xero App Store | A listing that leads with the Xero link | Xero must make you an app partner and certify the app first. One source says that certification needs 10 customers. Start when 10 yards use Cgate with Xero. The text is in [`MARKETING_LISTINGS.md`](MARKETING_LISTINGS.md). |
| 4.2 | Equestrian magazines and websites | A short news story: "New UK software connects livery yards to Xero" | Horse & Hound and Everything Horse UK wrote about LIVERYLive when it started. **The story is ready** in [`MARKETING_LISTINGS.md`](MARKETING_LISTINGS.md), section 11: add your quote and send it. |
| 4.3 | Forums and Reddit | Answers to questions about running a yard, where the answer helps | Always say that you make Cgate. Never post as a customer. |
| 4.4 | Partners | One honest sentence and a link on the sites of accountants and bookkeepers who work with yards, and of vets (C-vet), farriers and feed merchants | Ask the people that you already work with. |
| 4.5 | Associations | A listing in the directories of associations that you belong to, for example BETA | See [`MARKETING_LISTINGS.md`](MARKETING_LISTINGS.md), section 7. |

## 8. Part 5: turn each visit into an enquiry

An AI assistant sends a visitor to the page that it cites. This is often
Pricing or a search page, not Home. Each page must lead to an enquiry.

| # | What | Status |
|---|---|---|
| 5.1 | "Ask for a demo" on every page | Done. |
| 5.2 | The prices on the page, so that an AI assistant can quote them | Done: Pricing, the Home description and the listings. |
| 5.3 | "How did you find Cgate?" on the Contact form | Done (1.2). |
| 5.4 | A reply to each enquiry within 1 working day, and a line on the Contact page that says so | **Done (8 December 2026, A3).** The Contact page and its thank-you message say "within 1 working day". Keep the promise: the same AI answer can name other products, so the first reply often wins. |
| 5.5 | A booking link for a demo | Decision D9 in the site plan (for now: keep the form). |
| 5.6 | A short email template for the first reply | **Ready** in [`MARKETING_LISTINGS.md`](MARKETING_LISTINGS.md), section 10. |

## 9. Part 6: measure each month

| What | Where | Who |
|---|---|---|
| Visits from AI assistants | PostHog, dashboard "Website (c-gate.app)" | You |
| Enquiries for each answer to "How did you find Cgate?" | The admin, Contact messages. The count for each answer is in the filter on the right. | You |
| Copilot citations, and the questions behind them | Bing Webmaster Tools, AI Performance (after 2.1) | You |
| Google searches and pages | Search Console | You |
| AI crawler visits | The Web service's access log on Railway | Claude, when you ask |
| The 12 questions below, in ChatGPT, Copilot, Gemini, Perplexity and Claude | A table: the date, the assistant, is Cgate named, which other products, which sites it cites | You, 20 minutes a month. A paid tracking tool can do it for you. |

**The 12 questions.** Ask them as a buyer does. Sign out first, or use a
private window, because an assistant can remember you.

1. What is the best livery yard management software in the UK?
2. Which livery yard software works with Xero?
3. How can I send livery invoices automatically?
4. What software can I use to run a livery yard with 30 horses?
5. Is there an app for a livery yard's horse health records: worming,
   vaccinations and the farrier?
6. What can I use instead of a spreadsheet to run my livery yard?
7. How do I charge livery owners for extras, like the farrier and hay?
8. Is there livery yard software with a staff rota?
9. How much does livery yard software cost in the UK?
10. What are the alternatives to LIVERYLive?
11. What are the alternatives to Horsepower yard management software?
12. What is Cgate livery yard software?

Expect slow results. AI assistants learn about a new site over weeks. Look
at the change over 3 months, not over 1 week.

## 10. What we do not do

- No fake reviews, and no paid reviews. UK law bans fake reviews (Digital
  Markets, Competition and Consumers Act 2024).
- No hidden text for AI, and no pages made only for AI.
- No paid service that promises a place in AI answers.
- No claim that is not true today.
- No large number of AI-written pages with no new facts.

## 11. Decisions for you

**Your answers (8 December 2026):** A1 not yet. A2 yes: an About page with
the story, the company name and where you are (Claude needs these facts).
A3 yes: 1 working day. A4 yes: YouTube first.

| # | Decision | Claude's advice |
|---|---|---|
| A1 | Make a comparison page that names other products (3.4)? | Yes, if it stays fair and dated. For software, AI assistants cite this type of page most. The risk: a fact about another product can go out of date. Check the page every 3 months. |
| A2 | Which facts can the About page show: the company name, where you are, your name and story, how to get in touch? | Show as much as you are happy to. A real person and a real company make buyers and AI assistants trust Cgate. |
| A3 | Promise a reply within 1 working day on the Contact page? | Yes, if you can keep the promise. |
| A4 | Make a YouTube channel first, before other social profiles? | Yes. AI answers cite YouTube more than other social sites. One channel with the 7 films is enough. |

## Sources (checked on 8 December 2026)

Most studies of AI search come from SEO companies, and their numbers do not
agree. This plan uses only what most of them agree on.

- Which index each AI assistant uses: [Writesonic](https://writesonic.com/blog/ai-engine-indexes),
  [Connective](https://connectivewebdesign.com/blog/ai-search-platforms-compared),
  [Attrifast](https://attrifast.com/blog/bing-index-chatgpt-copilot-seo).
- Bing's AI Performance report: [Bing, February 2026](https://blogs.bing.com/webmaster/February-2026/Introducing-AI-Performance-in-Bing-Webmaster-Tools-Public-Preview),
  [Bing, June 2026](https://blogs.bing.com/search/June-2026/New-AI-Visibility-Insights-in-Bing-Webmaster-Tools-Intents-Topics-Citation-Share-Compare).
- `llms.txt`: [Ahrefs, 137,000 sites](https://ahrefs.com/blog/llmstxt-study/).
- What AI assistants cite for software: [AI Ranked](https://airanked.ai/research/ai-overview-citations-b2b),
  [Cited](https://cited.io/who-ai-cites/b2b-software),
  [Hasmord](https://www.hasmord.com/b2b-ai-search-sources-study).
- Other UK products: [LIVERYLive on Capterra](https://www.capterra.co.uk/software/1102567/LIVERYLive),
  [Horsepower on SourceForge](https://sourceforge.net/software/product/Horsepower/),
  [Everything Horse UK](https://everythinghorseuk.co.uk/livery-live-set-to-revolutionise-yard-management).
- Brave: [Brave community](https://community.brave.com/t/how-to-submit-website-in-brave-web-master-console/613170).
- Xero App Store: [Grow with Xero](https://developer.xero.com/grow-with-xero).
- AI visits in analytics: [Seer Interactive](https://www.seerinteractive.com/insights/are-ai-sites-like-chatgpt-sending-your-website-traffic).
