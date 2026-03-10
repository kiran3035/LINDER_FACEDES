"""Self-hosted demo pages for deterministic Lindner demos."""

from __future__ import annotations

from dataclasses import dataclass
from html import escape


@dataclass(frozen=True)
class DemoListing:
    slug: str
    name: str
    description: str
    opportunity_slugs: tuple[str, ...]


@dataclass(frozen=True)
class DemoOpportunity:
    slug: str
    listing_slug: str
    bid_number: str
    title: str
    issuer: str
    issue_date: str
    due_date: str
    estimated_value: str
    location: str
    contact_name: str
    contact_email: str
    contact_phone: str
    summary_paragraphs: tuple[str, ...]
    qualification_items: tuple[str, ...]


LISTINGS: dict[str, DemoListing] = {
    "public-sector": DemoListing(
        slug="public-sector",
        name="Public Sector Opportunity Board",
        description=(
            "Government-led facade, glazing, and building-envelope projects chosen "
            "for repeatable Lindner demos."
        ),
        opportunity_slugs=(
            "riverside-justice-center-curtain-wall",
            "houston-federal-courthouse-facade",
            "charlotte-airport-terminal-envelope",
        ),
    ),
    "private-development": DemoListing(
        slug="private-development",
        name="Private Development Feed",
        description=(
            "Commercial and institutional projects with a mix of strong fits and "
            "low-fit noise to demonstrate scoring behavior."
        ),
        opportunity_slugs=(
            "miami-cancer-center-curtain-wall",
            "chicago-mixed-use-glazing-package",
            "phoenix-office-furniture-package",
        ),
    ),
}


OPPORTUNITIES: dict[str, DemoOpportunity] = {
    "riverside-justice-center-curtain-wall": DemoOpportunity(
        slug="riverside-justice-center-curtain-wall",
        listing_slug="public-sector",
        bid_number="RFP-2026-0042",
        title="Unitized Curtain Wall System for Riverside Justice Center",
        issuer="Department of General Services, Capital Projects Division",
        issue_date="March 2, 2026",
        due_date="April 15, 2026",
        estimated_value="$2,400,000",
        location="Project Location: Riverside County, California",
        contact_name="Jane Smith",
        contact_email="j.smith@demo.example.gov",
        contact_phone="(555) 987-6543",
        summary_paragraphs=(
            "The Department of General Services invites qualified facade contractors to submit proposals for the complete design, engineering, fabrication, and installation of a unitized curtain wall system for the new Riverside Justice Center.",
            "The project includes approximately 18,500 square feet of aluminum-framed, double-glazed curtain wall with integrated spandrel panels, thermal analysis, shop drawings, installation, sealants, and a 10-year weathertight warranty.",
            "This public courthouse project requires AAMA-certified installation practices, coordination with structural steel trades, and delivery of a high-performance building envelope aligned to California energy requirements.",
        ),
        qualification_items=(
            "Minimum five years of curtain wall installation experience on public projects.",
            "Completion of at least three exterior wall projects above $1 million in the past seven years.",
            "Valid California contractor license with glazing or general building scope.",
        ),
    ),
    "houston-federal-courthouse-facade": DemoOpportunity(
        slug="houston-federal-courthouse-facade",
        listing_slug="public-sector",
        bid_number="RFQ-2026-0187",
        title="Facade Replacement and Glazing Package for Houston Federal Courthouse",
        issuer="General Services Administration, Region 7",
        issue_date="March 5, 2026",
        due_date="March 19, 2026",
        estimated_value="$9,200,000",
        location="Project Location: Houston, Texas",
        contact_name="Marcus Hale",
        contact_email="marcus.hale@gsa.demo.gov",
        contact_phone="(713) 555-0108",
        summary_paragraphs=(
            "The General Services Administration seeks qualifications for a phased courthouse facade modernization program including curtain wall replacement, blast-resistant glazing, insulated metal panels, and air-water barrier improvements.",
            "The selected team will engineer, fabricate, and install a secure exterior wall system while maintaining partial building operations and coordinating after-hours access windows.",
            "This federal government project emphasizes envelope performance, schedule control, mockups, and proven delivery on occupied civic buildings in Texas.",
        ),
        qualification_items=(
            "Demonstrated federal courthouse or embassy facade delivery within the last ten years.",
            "Ability to perform staged installation on occupied facilities with security screening.",
            "References for three comparable glazing or building-envelope packages above $5 million.",
        ),
    ),
    "charlotte-airport-terminal-envelope": DemoOpportunity(
        slug="charlotte-airport-terminal-envelope",
        listing_slug="public-sector",
        bid_number="IFB-2026-0911",
        title="Terminal Expansion Exterior Wall and Rainscreen Package",
        issuer="Charlotte Douglas International Airport",
        issue_date="March 8, 2026",
        due_date="April 29, 2026",
        estimated_value="$6,100,000",
        location="Project Location: Charlotte, North Carolina",
        contact_name="Alicia Kent",
        contact_email="alicia.kent@clt-demo.gov",
        contact_phone="(704) 555-0232",
        summary_paragraphs=(
            "Charlotte Douglas International Airport requests bids for the exterior wall package on a terminal expansion including unitized glazing, insulated metal back-pan assemblies, aluminum plate panels, and a ventilated rainscreen system.",
            "Scope covers engineering coordination, fabrication, just-in-time delivery, field installation, sealants, and closeout documentation for a complex transportation project with strict phasing.",
            "The airport authority is prioritizing teams with strong envelope coordination, large-panel handling experience, and airport or transit-oriented project delivery.",
        ),
        qualification_items=(
            "Airport, transit, or transportation envelope project experience.",
            "Ability to coordinate phased work with active terminal operations.",
            "Documented QA/QC process for glazing and rainscreen installation.",
        ),
    ),
    "miami-cancer-center-curtain-wall": DemoOpportunity(
        slug="miami-cancer-center-curtain-wall",
        listing_slug="private-development",
        bid_number="RFP-2026-2271",
        title="Cancer Center Tower Curtain Wall and Metal Panel System",
        issuer="Biscayne Health Development Partners",
        issue_date="March 4, 2026",
        due_date="April 18, 2026",
        estimated_value="$8,800,000",
        location="Project Location: Miami, Florida",
        contact_name="Elena Ruiz",
        contact_email="eruiz@biscayne-demo.com",
        contact_phone="(305) 555-0194",
        summary_paragraphs=(
            "Biscayne Health Development Partners is soliciting proposals for the design-assist, fabrication, and installation of a unitized curtain wall, sunshade, and aluminum composite panel package for a new 14-story cancer treatment tower.",
            "The healthcare project includes low-e glazing, shadow-box spandrel panels, prefabricated anchors, thermal breaks, and accelerated floor-by-floor installation aligned to a fast-track delivery schedule.",
            "The owner wants teams with hospital facade experience, detailed mockup capability, and strong coordination across structure, waterproofing, and interior transitions.",
        ),
        qualification_items=(
            "Healthcare or hospital envelope project experience within the last seven years.",
            "Ability to provide design-assist support and mockup testing.",
            "Capacity to fabricate and install high-performance glazing systems above $5 million.",
        ),
    ),
    "chicago-mixed-use-glazing-package": DemoOpportunity(
        slug="chicago-mixed-use-glazing-package",
        listing_slug="private-development",
        bid_number="RFQ-2026-3340",
        title="Mixed-Use Tower Glazing and Exterior Skin Package",
        issuer="Lakeshore Crescent Development Group",
        issue_date="March 7, 2026",
        due_date="May 5, 2026",
        estimated_value="$4,700,000",
        location="Project Location: Chicago, Illinois",
        contact_name="Ben Ortega",
        contact_email="bortega@lakeshore-demo.com",
        contact_phone="(312) 555-0166",
        summary_paragraphs=(
            "Lakeshore Crescent Development Group is requesting qualifications for a downtown mixed-use tower package including window wall, storefront, feature glazing, and selected metal panel soffits.",
            "The project has strong glazing content but a narrower scope than a full envelope package, making it a useful medium-fit opportunity for Lindner scoring demonstrations.",
            "The development team values urban high-rise coordination, prefabrication planning, and installation sequencing in constrained logistics conditions.",
        ),
        qualification_items=(
            "High-rise glazing experience in dense urban settings.",
            "Coordination with tower crane and prefabrication delivery plans.",
            "References for at least two commercial glazing packages above $3 million.",
        ),
    ),
    "phoenix-office-furniture-package": DemoOpportunity(
        slug="phoenix-office-furniture-package",
        listing_slug="private-development",
        bid_number="IFB-2026-1104",
        title="Corporate Campus Office Furniture Procurement",
        issuer="Sonoran Workplace Services",
        issue_date="March 9, 2026",
        due_date="March 28, 2026",
        estimated_value="$180,000",
        location="Project Location: Phoenix, Arizona",
        contact_name="Holly Dean",
        contact_email="holly.dean@sonoran-demo.com",
        contact_phone="(602) 555-0141",
        summary_paragraphs=(
            "Sonoran Workplace Services seeks bids for furniture procurement, delivery, and installation for a new corporate campus in Phoenix.",
            "The scope focuses on workstations, conference tables, seating, and storage systems with no facade, glazing, curtain wall, cladding, or exterior envelope work.",
            "This low-fit package is intentionally included to demonstrate that the scoring engine can separate noise from genuine Lindner opportunities.",
        ),
        qualification_items=(
            "Furniture supply and installation references.",
            "Ability to coordinate phased deliveries.",
            "Manufacturer warranties for interior furnishings.",
        ),
    ),
}


def get_catalog() -> dict[str, object]:
    """Return demo catalog metadata."""
    return {
        "listings": {
            slug: {
                "name": listing.name,
                "description": listing.description,
                "opportunities": list(listing.opportunity_slugs),
            }
            for slug, listing in LISTINGS.items()
        },
        "opportunities": {
            slug: {
                "bid_number": opportunity.bid_number,
                "title": opportunity.title,
                "issuer": opportunity.issuer,
                "due_date": opportunity.due_date,
                "estimated_value": opportunity.estimated_value,
                "location": opportunity.location,
            }
            for slug, opportunity in OPPORTUNITIES.items()
        },
    }


def render_home_page() -> str:
    cards = []
    for listing in LISTINGS.values():
        cards.append(
            f"""
            <article class="card">
              <h2>{escape(listing.name)}</h2>
              <p>{escape(listing.description)}</p>
              <a href="/demo/listings/{escape(listing.slug)}.html">Open listing page</a>
            </article>
            """
        )

    return _wrap_page(
        title="Lindner Demo Procurement Pages",
        body=f"""
        <section class="hero">
          <p class="eyebrow">Deterministic demo content</p>
          <h1>Self-hosted opportunity pages for Lindner demos</h1>
          <p>
            These pages are intentionally stable so the Lindner Bid Intelligence crawler can
            demonstrate discovery, parsing, scoring, and review flows without relying on
            external websites or live customer data.
          </p>
        </section>
        <section class="grid">
          {''.join(cards)}
        </section>
        """,
    )


def render_listing_page(listing_slug: str) -> str | None:
    listing = LISTINGS.get(listing_slug)
    if not listing:
        return None

    rows = []
    for opportunity_slug in listing.opportunity_slugs:
        opportunity = OPPORTUNITIES[opportunity_slug]
        rows.append(
            f"""
            <tr>
              <td><a href="/demo/opportunities/{escape(opportunity.slug)}.html">{escape(opportunity.bid_number)}</a></td>
              <td><a href="/demo/opportunities/{escape(opportunity.slug)}.html">{escape(opportunity.title)}</a></td>
              <td>{escape(opportunity.issuer)}</td>
              <td>{escape(opportunity.due_date)}</td>
              <td>{escape(opportunity.estimated_value)}</td>
            </tr>
            """
        )

    return _wrap_page(
        title=listing.name,
        body=f"""
        <section class="hero compact">
          <p class="eyebrow">Demo listing page</p>
          <h1>{escape(listing.name)}</h1>
          <p>{escape(listing.description)}</p>
        </section>
        <section class="card">
          <table>
            <thead>
              <tr>
                <th>Bid Number</th>
                <th>Opportunity</th>
                <th>Issuer</th>
                <th>Due Date</th>
                <th>Estimated Value</th>
              </tr>
            </thead>
            <tbody>
              {''.join(rows)}
            </tbody>
          </table>
        </section>
        """,
    )


def render_opportunity_page(opportunity_slug: str) -> str | None:
    opportunity = OPPORTUNITIES.get(opportunity_slug)
    if not opportunity:
        return None

    paragraphs = "".join(
        f"<p>{escape(paragraph)}</p>" for paragraph in opportunity.summary_paragraphs
    )
    qualifications = "".join(
        f"<li>{escape(item)}</li>" for item in opportunity.qualification_items
    )

    return _wrap_page(
        title=opportunity.title,
        body=f"""
        <section class="hero compact">
          <p class="eyebrow">Demo opportunity detail</p>
          <h1>{escape(opportunity.bid_number)}: {escape(opportunity.title)}</h1>
          <p>This page is hosted by the Lindner demo API so the crawler can fetch a reliable, fully controlled source.</p>
        </section>
        <section class="layout">
          <article class="card">
            <h2>Solicitation Summary</h2>
            <table class="meta">
              <tr><th>Bid Number</th><td>{escape(opportunity.bid_number)}</td></tr>
              <tr><th>Issuing Agency</th><td><span class="agency-name">{escape(opportunity.issuer)}</span></td></tr>
              <tr><th>Issue Date</th><td>{escape(opportunity.issue_date)}</td></tr>
              <tr><th>Due Date</th><td>{escape(opportunity.due_date)}</td></tr>
              <tr><th>Estimated Value</th><td>{escape(opportunity.estimated_value)}</td></tr>
              <tr><th>Location</th><td>{escape(opportunity.location)}</td></tr>
              <tr><th>Contact</th><td>Contact: {escape(opportunity.contact_name)}, {escape(opportunity.contact_email)}, {escape(opportunity.contact_phone)}</td></tr>
            </table>
          </article>
          <article class="card">
            <h2>Scope of Work</h2>
            {paragraphs}
          </article>
          <article class="card">
            <h2>Minimum Qualifications</h2>
            <ul>
              {qualifications}
            </ul>
          </article>
        </section>
        """,
    )


def _wrap_page(*, title: str, body: str) -> str:
    return f"""<!DOCTYPE html>
<html lang="en">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <title>{escape(title)}</title>
    <style>
      :root {{
        color-scheme: light;
        --page-bg: #f3f1ea;
        --panel: #fffdfa;
        --border: #d7d0c2;
        --ink: #1e2430;
        --muted: #56606f;
        --accent: #8c4b2f;
        --accent-strong: #6f341d;
      }}
      * {{ box-sizing: border-box; }}
      body {{
        margin: 0;
        font-family: Georgia, "Times New Roman", serif;
        color: var(--ink);
        background:
          radial-gradient(circle at top left, #fdf7ee 0%, transparent 35%),
          linear-gradient(180deg, #efe8db 0%, var(--page-bg) 100%);
      }}
      main {{
        max-width: 1100px;
        margin: 0 auto;
        padding: 32px 20px 48px;
      }}
      .hero {{
        margin-bottom: 24px;
        padding: 28px;
        border: 1px solid var(--border);
        background: rgba(255, 253, 250, 0.86);
        border-radius: 22px;
        box-shadow: 0 12px 32px rgba(38, 32, 24, 0.08);
      }}
      .hero.compact {{
        padding: 22px 24px;
      }}
      .eyebrow {{
        margin: 0 0 8px;
        font-size: 12px;
        letter-spacing: 0.16em;
        text-transform: uppercase;
        color: var(--accent-strong);
      }}
      h1, h2 {{
        margin: 0 0 12px;
        line-height: 1.1;
      }}
      h1 {{ font-size: clamp(2rem, 3vw, 3.2rem); }}
      h2 {{ font-size: 1.35rem; }}
      p {{
        margin: 0 0 12px;
        line-height: 1.65;
        color: var(--muted);
      }}
      a {{
        color: var(--accent-strong);
        text-decoration: none;
        font-weight: 700;
      }}
      a:hover {{ text-decoration: underline; }}
      .grid {{
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(260px, 1fr));
        gap: 18px;
      }}
      .layout {{
        display: grid;
        gap: 18px;
      }}
      .card {{
        border: 1px solid var(--border);
        background: var(--panel);
        border-radius: 20px;
        padding: 22px;
        box-shadow: 0 10px 24px rgba(38, 32, 24, 0.06);
      }}
      table {{
        width: 100%;
        border-collapse: collapse;
      }}
      th, td {{
        padding: 12px 10px;
        text-align: left;
        border-bottom: 1px solid #ece5d8;
        vertical-align: top;
      }}
      thead th, .meta th {{
        color: var(--muted);
        font-size: 0.8rem;
        text-transform: uppercase;
        letter-spacing: 0.08em;
      }}
      .meta th {{
        width: 180px;
      }}
      ul {{
        margin: 0;
        padding-left: 20px;
        color: var(--muted);
        line-height: 1.65;
      }}
      @media (max-width: 720px) {{
        main {{ padding: 18px 14px 28px; }}
        .card, .hero {{ padding: 18px; border-radius: 16px; }}
        th, td {{ padding: 10px 8px; }}
        .meta th {{ width: 120px; }}
      }}
    </style>
  </head>
  <body>
    <main>
      {body}
    </main>
  </body>
</html>
"""
