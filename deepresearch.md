Here is the cheapest possible route to build a Westlaw-style research backend today as an engineer, without paying six-figure vendor contracts.

⸻

1. Primary Source Law (Free but messy)

You get federal + most state opinions free.

A. CourtListener – Free Law Project (0$)

This is your cornerstone.
They provide:
	•	Full-text federal case law
	•	Many state opinions
	•	Citation network
	•	Metadata
	•	Bulk downloads (JSON + XML)
	•	Daily updates

This alone covers ~4 million opinions.

Cost: Free.

Why essential:
It gives you 70–80% of the raw case law corpus you need.

Limitations:
	•	Some state courts not included
	•	Formatting varies
	•	No historical backfill beyond what they have scanned
	•	No statutes or regulations
	•	No editorial enrichment (headnotes, summaries)

⸻

B. GovInfo + Federal Register + CFR (0$)

These cover:
	•	USC (but not official Title 26 fully structured)
	•	CFR (machine-readable XML)
	•	Public Laws
	•	Federal Register

Cost: Free.

Limitations:
	•	Formatting is inconsistent
	•	No state statutes
	•	Hard to work with unless you build a parser

⸻

C. State Websites (0$ but painful)

Some states provide:
	•	HTML/PDF case opinions
	•	Statutes
	•	Regulations.

⸻

2. Secondary source substitute (Cheap / DIY)

You cannot afford treatises or West Headnotes.
So you replace them with LLM-generated:
	•	Case summaries
	•	Issue tagging (taxonomy)
	•	Citation graph enrichment
	•	Embeddings for semantic search



⸻

3. Dockets / filings (Optional cheap route)

Federal docket data is hard.

Cheapest realistic option:

CourtListener RECAP (free)
	•	Gives you free PACER mirror data for cases that users have downloaded.
	•	Partial, but you get millions of filings.

Cost: 0$


⸻

4. Infrastructure you need to build yourself

You, as an engineer, must build the following:

A. Ingestion pipelines
	•	Scrape → parse → normalize → convert → store
	•	PDF → text extraction
	•	XML/HTML cleaning
	•	Canonical IDs for cases

B. Citation graph builder

Parse:
	•	“123 F.3d 456”
	•	“Id.”
	•	“See also”
	•	“Slip op.”

Use regex + heuristics + LLM corrections.

C. Indexing layer

Use:
	•	OR pgvector + Postgres

D. LLM-powered enrichment layer

Generate:
	•	Headnotes substitute
	•	Summaries
	•	Issue tags (taxonomy you design)
	•	Embeddings for each case paragraph
	•	Holding extraction (cheap with LLM)

E. Search engine

Implement hybrid search:
	•	BM25 (keyword)
	•	Vector search (semantic)
	•	Reranker (LLM-based)
	•	Clustering by issue
