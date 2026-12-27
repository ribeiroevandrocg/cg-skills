#!/usr/bin/env python3
"""ChatGuru Executive Monthly Deck Generator (`cg-report`).

Renders a validated `report-data.json` payload into:
  1. A self-contained, responsive 16:9 interactive HTML5 slide deck with native SVG charts.
  2. An optional print-perfect 16:9 PDF via local headless Chrome/Brave/Chromium.

Zero third-party dependencies (Python 3 standard library only).
"""

from __future__ import annotations

import argparse
import html
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
from collections.abc import Callable
from functools import lru_cache
from pathlib import Path
from typing import Any

ASSETS_DIR = Path(__file__).resolve().parent.parent / "templates" / "assets"


@lru_cache(maxsize=4)
def _load_asset(filename: str) -> str:
    return (ASSETS_DIR / filename).read_text(encoding="utf-8")


CHROME_CANDIDATES = [
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Brave Browser.app/Contents/MacOS/Brave Browser",
    "/Applications/Chromium.app/Contents/MacOS/Chromium",
    "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
]

CHROME_BIN_NAMES = [
    "google-chrome",
    "google-chrome-stable",
    "chromium",
    "chromium-browser",
    "brave-browser",
]

TYPE_LABELS = {
    "feature": ("Feature", "badge-feature"),
    "bug": ("Bugfix", "badge-bug"),
    "tech": ("Técnico", "badge-tech"),
}

PRIORITY_CLASSES = {
    "alta": "prio-high",
    "média": "prio-med",
    "media": "prio-med",
    "baixa": "prio-low",
}


def esc(value: Any) -> str:
    """Safely HTML-escape any dynamic value."""
    if value is None:
        return ""
    return html.escape(str(value), quote=True)


def safe_url(url: Any) -> str:
    """Allow only http/https links; return empty string otherwise."""
    if not isinstance(url, str):
        return ""
    stripped = url.strip()
    if stripped.startswith(("https://", "http://")):
        return html.escape(stripped, quote=True)
    return ""


def normalize_payload(raw: dict[str, Any], cli_include_hours: bool | None = None, cli_theme: str | None = None) -> dict[str, Any]:
    """Validate required fields and apply safe defaults to the deck payload."""
    if not isinstance(raw, dict):
        raise TypeError("Payload JSON deve ser um objeto na raiz.")

    meta_in = raw.get("meta")
    if not isinstance(meta_in, dict):
        raise TypeError("Campo obrigatório 'meta' ausente ou inválido.")

    meta = {
        "title": str(meta_in.get("title") or "Resumo Mensal de Entregas"),
        "period_label": str(meta_in.get("period_label") or ""),
        "date_range": str(meta_in.get("date_range") or ""),
        "author": str(meta_in.get("author") or ""),
        "role_or_squad": str(meta_in.get("role_or_squad") or "Engenharia • ChatGuru"),
        "scope": str(meta_in.get("scope") or "individual").lower(),
        "tagline": str(meta_in.get("tagline") or ""),
    }

    opts_in = raw.get("options") if isinstance(raw.get("options"), dict) else {}
    include_hours = bool(opts_in.get("include_hours", False))
    if cli_include_hours is not None:
        include_hours = cli_include_hours

    theme = str(opts_in.get("theme") or "light").lower()
    if cli_theme:
        theme = cli_theme.lower()
    if theme not in ("light", "dark"):
        theme = "light"

    options = {
        "include_hours": include_hours,
        "theme": theme,
        "brand_name": str(opts_in.get("brand_name") or "ChatGuru"),
    }

    kpis_in = raw.get("kpis") if isinstance(raw.get("kpis"), list) else []
    kpis = []
    for item in kpis_in[:4]:
        if isinstance(item, dict) and item.get("label") is not None:
            accent = str(item.get("accent") or "primary").lower()
            if accent not in ("primary", "success", "info", "warning", "neutral"):
                accent = "primary"
            kpis.append(
                {
                    "label": str(item.get("label", "")),
                    "value": str(item.get("value", "0")),
                    "detail": str(item.get("detail", "")),
                    "accent": accent,
                }
            )

    summary_in = raw.get("executive_summary") if isinstance(raw.get("executive_summary"), list) else []
    executive_summary = [str(s).strip() for s in summary_in if str(s).strip()][:5]

    initiatives_in = raw.get("initiatives") if isinstance(raw.get("initiatives"), list) else []
    initiatives = []
    for init in initiatives_in:
        if not isinstance(init, dict) or not init.get("name"):
            continue
        deliveries = []
        for d in (init.get("deliveries") if isinstance(init.get("deliveries"), list) else [])[:5]:
            if isinstance(d, dict) and d.get("title"):
                dtype = str(d.get("type") or "feature").lower()
                if dtype not in TYPE_LABELS:
                    dtype = "feature"
                deliveries.append(
                    {
                        "id": str(d.get("id") or ""),
                        "title": str(d.get("title") or ""),
                        "type": dtype,
                        "url": safe_url(d.get("url")),
                    }
                )
        initiatives.append(
            {
                "epic_key": str(init.get("epic_key") or ""),
                "name": str(init.get("name") or ""),
                "status": str(init.get("status") or "Concluído"),
                "impact": str(init.get("impact") or ""),
                "deliveries": deliveries,
            }
        )

    highlights_in = raw.get("highlights") if isinstance(raw.get("highlights"), list) else []
    highlights = []
    for h in highlights_in[:3]:
        if isinstance(h, dict) and h.get("title"):
            highlights.append(
                {
                    "tag": str(h.get("tag") or "Destaque"),
                    "title": str(h.get("title") or ""),
                    "problem": str(h.get("problem") or ""),
                    "solution": str(h.get("solution") or ""),
                    "outcome": str(h.get("outcome") or ""),
                }
            )

    bd_in = raw.get("breakdown") if isinstance(raw.get("breakdown"), dict) else {}
    breakdown = {
        "feature": max(0, int(bd_in.get("feature", 0) or 0)),
        "bug": max(0, int(bd_in.get("bug", 0) or 0)),
        "tech": max(0, int(bd_in.get("tech", 0) or 0)),
    }

    collab_in = raw.get("collaboration") if isinstance(raw.get("collaboration"), dict) else {}
    collaboration = {
        "prs_reviewed": max(0, int(collab_in.get("prs_reviewed", 0) or 0)),
        "prs_merged": max(0, int(collab_in.get("prs_merged", 0) or 0)),
        "highlights": [str(x).strip() for x in (collab_in.get("highlights") or []) if str(x).strip()][:4],
    }

    hours_in = raw.get("effort_hours") if isinstance(raw.get("effort_hours"), list) else []
    effort_hours = []
    for e in hours_in:
        if isinstance(e, dict) and e.get("category"):
            hrs = max(0.0, float(e.get("hours", 0) or 0))
            if hrs > 0:
                effort_hours.append({"category": str(e["category"]), "hours": hrs})
    effort_hours.sort(key=lambda x: x["hours"], reverse=True)

    challenges_in = raw.get("challenges") if isinstance(raw.get("challenges"), list) else []
    challenges = [
        {"title": str(c.get("title", "")), "mitigation": str(c.get("mitigation", ""))}
        for c in challenges_in[:5]
        if isinstance(c, dict) and c.get("title")
    ]

    next_in = raw.get("next_steps") if isinstance(raw.get("next_steps"), list) else []
    next_steps = [
        {
            "title": str(n.get("title", "")),
            "priority": str(n.get("priority") or "Alta"),
            "note": str(n.get("note") or ""),
        }
        for n in next_in[:6]
        if isinstance(n, dict) and n.get("title")
    ]

    asks_in = raw.get("leadership_asks") if isinstance(raw.get("leadership_asks"), list) else []
    leadership_asks = [str(a).strip() for a in asks_in if str(a).strip()][:3]

    return {
        "meta": meta,
        "options": options,
        "kpis": kpis,
        "executive_summary": executive_summary,
        "initiatives": initiatives,
        "highlights": highlights,
        "breakdown": breakdown,
        "collaboration": collaboration,
        "effort_hours": effort_hours,
        "challenges": challenges,
        "next_steps": next_steps,
        "leadership_asks": leadership_asks,
    }


def render_donut_svg(breakdown: dict[str, int]) -> str:
    """Generate a crisp inline SVG donut chart for delivery composition."""
    segments = [
        ("Features & Evoluções", breakdown.get("feature", 0), "#059669"),
        ("Bugfixes & Estabilidade", breakdown.get("bug", 0), "#D97706"),
        ("Técnico, Infra & Docs", breakdown.get("tech", 0), "#0284C7"),
    ]
    total = sum(v for _, v, _ in segments)
    radius = 84
    stroke = 28
    cx = cy = 115
    circumference = 2 * math.pi * radius

    circles = []
    if total == 0:
        circles.append(
            f'<circle cx="{cx}" cy="{cy}" r="{radius}" fill="none" stroke="var(--border)" stroke-width="{stroke}" />'
        )
    else:
        offset = 0.0
        for _, value, color in segments:
            if value <= 0:
                continue
            frac = value / total
            dash = frac * circumference
            gap = circumference - dash
            circles.append(
                f'<circle cx="{cx}" cy="{cy}" r="{radius}" fill="none" stroke="{color}" '
                f'stroke-width="{stroke}" stroke-dasharray="{dash:.2f} {gap:.2f}" '
                f'stroke-dashoffset="{-offset:.2f}" transform="rotate(-90 {cx} {cy})" />'
            )
            offset += dash

    legend_rows = []
    for label, value, color in segments:
        pct = round((value / total) * 100) if total > 0 else 0
        legend_rows.append(
            f"""
            <div class="legend-row">
              <span class="legend-dot" style="background:{color}"></span>
              <span class="legend-label">{esc(label)}</span>
              <span class="legend-val">{value} <small>({pct}%)</small></span>
            </div>
            """
        )

    return f"""
    <div class="donut-wrap">
      <svg viewBox="0 0 230 230" width="220" height="220" class="donut-svg" aria-label="Composição das entregas">
        {"".join(circles)}
        <text x="{cx}" y="{cy - 4}" text-anchor="middle" class="donut-total">{total}</text>
        <text x="{cx}" y="{cy + 20}" text-anchor="middle" class="donut-sub">entregas</text>
      </svg>
      <div class="donut-legend">
        {"".join(legend_rows)}
      </div>
    </div>
    """


def render_hours_svg(effort_hours: list[dict[str, Any]]) -> str:
    """Generate a crisp inline SVG horizontal bar chart for effort distribution."""
    items = effort_hours[:7]
    total = sum(i["hours"] for i in items)
    max_h = max((i["hours"] for i in items), default=1.0)

    bar_colors = ["#059669", "#0D9488", "#0284C7", "#2563EB", "#D97706", "#64748B", "#475569"]
    rows_html = []
    for idx, item in enumerate(items):
        hrs = item["hours"]
        pct = round((hrs / total) * 100) if total > 0 else 0
        width_pct = max(4.0, (hrs / max_h) * 100.0)
        color = bar_colors[idx % len(bar_colors)]
        hrs_fmt = f"{hrs:.1f}h".replace(".0h", "h")
        rows_html.append(
            f"""
            <div class="bar-row">
              <div class="bar-meta">
                <span class="bar-cat">{esc(item['category'])}</span>
                <span class="bar-num">{esc(hrs_fmt)} <small>({pct}%)</small></span>
              </div>
              <div class="bar-track">
                <div class="bar-fill" style="width:{width_pct:.1f}%; background:{color};"></div>
              </div>
            </div>
            """
        )

    total_fmt = f"{total:.1f}h".replace(".0h", "h")
    return f"""
    <div class="hours-chart">
      <div class="hours-total-pill">Total apurado no período: <strong>{esc(total_fmt)}</strong></div>
      <div class="bars-list">
        {"".join(rows_html)}
      </div>
    </div>
    """


def slide_shell(
    content_html: str,
    *,
    eyebrow: str,
    title: str,
    brand: str,
    period: str,
    index: int,
    total: int,
    extra_class: str = "",
) -> str:
    """Wrap standard content slides with consistent executive header and footer."""
    return f"""
    <section class="slide {extra_class}" data-slide="{index}">
      <header class="slide-header">
        <div>
          <div class="eyebrow">{esc(eyebrow)}</div>
          <h2 class="slide-title">{esc(title)}</h2>
        </div>
        <div class="header-pill">{esc(period)}</div>
      </header>
      <main class="slide-body">
        {content_html}
      </main>
      <footer class="slide-footer">
        <span class="footer-brand">{esc(brand)} • Resumo Executivo</span>
        <span class="footer-count">{index:02d} / {total:02d}</span>
      </footer>
    </section>
    """


def build_slides(data: dict[str, Any]) -> list[tuple[str, dict[str, Any]]]:
    """Assemble slide descriptors before wrapping with final slide indices."""
    meta = data["meta"]
    opts = data["options"]
    slides: list[tuple[str, dict[str, Any]]] = []

    # 1. Cover slide
    slides.append(("cover", {"meta": meta, "brand": opts["brand_name"]}))

    # 2. Executive Summary & KPIs
    slides.append(
        (
            "summary",
            {
                "eyebrow": "Visão Geral",
                "title": "Resumo Executivo & Indicadores",
                "kpis": data["kpis"],
                "bullets": data["executive_summary"],
            },
        )
    )

    # 3+. Initiatives (auto-paginated, max 4 per slide)
    initiatives = data["initiatives"]
    if initiatives:
        page_size = 4
        chunks = [initiatives[i : i + page_size] for i in range(0, len(initiatives), page_size)]
        for idx, chunk in enumerate(chunks, start=1):
            suffix = f" ({idx}/{len(chunks)})" if len(chunks) > 1 else ""
            slides.append(
                (
                    "initiatives",
                    {
                        "eyebrow": "Entregas do Período",
                        "title": f"Principais Iniciativas & Épicos{suffix}",
                        "items": chunk,
                    },
                )
            )

    # 4. Impact Highlights (optional if provided)
    if data["highlights"]:
        slides.append(
            (
                "highlights",
                {
                    "eyebrow": "Valor Entregue",
                    "title": "Destaques de Impacto",
                    "items": data["highlights"],
                },
            )
        )

    # 5. Quality, Breakdown & Collaboration
    bd = data["breakdown"]
    collab = data["collaboration"]
    if sum(bd.values()) > 0 or collab["prs_reviewed"] > 0 or collab["highlights"]:
        slides.append(
            (
                "quality",
                {
                    "eyebrow": "Engenharia & Time",
                    "title": "Qualidade, Composição & Colaboração",
                    "breakdown": bd,
                    "collaboration": collab,
                },
            )
        )

    # 6. Optional Effort Hours slide (ONLY when include_hours is True)
    if opts["include_hours"] and data["effort_hours"]:
        slides.append(
            (
                "hours",
                {
                    "eyebrow": "Alocação de Tempo",
                    "title": "Distribuição de Esforço no Período",
                    "effort_hours": data["effort_hours"],
                },
            )
        )

    # 7. Challenges & Mitigations (optional)
    if data["challenges"]:
        slides.append(
            (
                "challenges",
                {
                    "eyebrow": "Riscos & Aprendizados",
                    "title": "Desafios Enfrentados & Mitigações",
                    "items": data["challenges"],
                },
            )
        )

    # 8. Next Steps & Priorities (optional, rendered if next_steps or leadership_asks exist)
    if data["next_steps"] or data["leadership_asks"]:
        slides.append(
            (
                "next_steps",
                {
                    "eyebrow": "Próximo Ciclo",
                    "title": "Foco & Prioridades Seguintes",
                    "items": data["next_steps"],
                    "asks": data["leadership_asks"],
                },
            )
        )

    return slides


SlideRenderer = Callable[[dict[str, Any], dict[str, Any], str, str, int, int], str]


def _render_cover(
    ctx: dict[str, Any], data: dict[str, Any], brand: str, period: str, index: int, total: int
) -> str:
    meta = data["meta"]
    scope_map = {
        "individual": "Report Individual",
        "squad": "Visão de Squad",
        "projeto": "Visão de Projeto",
        "epico": "Visão de Épico",
    }
    scope_badge = scope_map.get(meta["scope"], "Report Executivo")
    tagline_html = f'<p class="cover-tagline">{esc(meta["tagline"])}</p>' if meta["tagline"] else ""
    date_html = f'<span class="cover-meta-sep">•</span><span>{esc(meta["date_range"])}</span>' if meta["date_range"] else ""
    return f"""
        <section class="slide slide-cover" data-slide="{index}">
          <svg class="cover-ornament" viewBox="0 0 600 600" aria-hidden="true">
            <circle cx="460" cy="140" r="240" fill="none" stroke="rgba(16,185,129,0.16)" stroke-width="1.5"/>
            <circle cx="460" cy="140" r="170" fill="none" stroke="rgba(16,185,129,0.12)" stroke-width="1.5"/>
            <circle cx="460" cy="140" r="100" fill="none" stroke="rgba(255,255,255,0.10)" stroke-width="1.5"/>
          </svg>
          <div class="cover-top">
            <span class="cover-brand">{esc(brand)}</span>
            <span class="cover-badge">{esc(scope_badge)}</span>
          </div>
          <div class="cover-main">
            <div class="cover-period">{esc(period)}</div>
            <h1 class="cover-title">{esc(meta["title"])}</h1>
            {tagline_html}
          </div>
          <div class="cover-bottom">
            <div class="cover-author-block">
              <div class="cover-author">{esc(meta["author"])}</div>
              <div class="cover-role">{esc(meta["role_or_squad"])} {date_html}</div>
            </div>
            <div class="cover-count">{index:02d} / {total:02d}</div>
          </div>
        </section>
        """


def _render_summary(
    ctx: dict[str, Any], data: dict[str, Any], brand: str, period: str, index: int, total: int
) -> str:
    kpi_cards = []
    for k in ctx["kpis"]:
        detail_html = f'<div class="kpi-detail">{esc(k["detail"])}</div>' if k["detail"] else ""
        kpi_cards.append(
            f"""
                <div class="kpi-card accent-{esc(k['accent'])}">
                  <div class="kpi-label">{esc(k['label'])}</div>
                  <div class="kpi-value">{esc(k['value'])}</div>
                  {detail_html}
                </div>
                """
        )
    bullets_html = "".join(f'<li><span class="bullet-mark"></span><span>{esc(b)}</span></li>' for b in ctx["bullets"])
    body = f"""
        <div class="kpi-grid kpi-cols-{max(1, len(kpi_cards))}">
          {"".join(kpi_cards)}
        </div>
        <div class="summary-panel">
          <div class="panel-heading">Destaques Executivos do Mês</div>
          <ul class="exec-list">
            {bullets_html}
          </ul>
        </div>
        """
    return slide_shell(body, eyebrow=ctx["eyebrow"], title=ctx["title"], brand=brand, period=period, index=index, total=total)


def _render_initiatives(
    ctx: dict[str, Any], data: dict[str, Any], brand: str, period: str, index: int, total: int
) -> str:
    cards = []
    for init in ctx["items"]:
        epic_html = f'<span class="epic-tag">{esc(init["epic_key"])}</span>' if init["epic_key"] else ""
        deliv_rows = []
        for d in init["deliveries"]:
            t_label, t_cls = TYPE_LABELS.get(d["type"], ("Feature", "badge-feature"))
            id_prefix = f"<strong>{esc(d['id'])}</strong> — " if d["id"] else ""
            if d["url"]:
                title_part = f'<a href="{d["url"]}" target="_blank" rel="noopener">{id_prefix}{esc(d["title"])}</a>'
            else:
                title_part = f'{id_prefix}{esc(d["title"])}'
            deliv_rows.append(
                f'<li><span class="type-badge {t_cls}">{esc(t_label)}</span><span class="deliv-text">{title_part}</span></li>'
            )
        deliv_ul = f'<ul class="deliv-list">{"".join(deliv_rows)}</ul>' if deliv_rows else ""
        cards.append(
            f"""
                <article class="init-card">
                  <div class="init-top">
                    <div class="init-title-wrap">
                      {epic_html}
                      <h3 class="init-name">{esc(init['name'])}</h3>
                    </div>
                    <span class="status-pill">{esc(init['status'])}</span>
                  </div>
                  <p class="init-impact">{esc(init['impact'])}</p>
                  {deliv_ul}
                </article>
                """
        )
    grid_cls = "init-grid-1" if len(cards) == 1 else "init-grid-2"
    body = f'<div class="init-grid {grid_cls}">{"".join(cards)}</div>'
    return slide_shell(body, eyebrow=ctx["eyebrow"], title=ctx["title"], brand=brand, period=period, index=index, total=total)


def _render_highlights(
    ctx: dict[str, Any], data: dict[str, Any], brand: str, period: str, index: int, total: int
) -> str:
    cards = []
    for h in ctx["items"]:
        cards.append(
            f"""
                <article class="hl-card">
                  <span class="hl-tag">{esc(h['tag'])}</span>
                  <h3 class="hl-title">{esc(h['title'])}</h3>
                  <div class="hl-row">
                    <span class="hl-k">Problema</span>
                    <p>{esc(h['problem'])}</p>
                  </div>
                  <div class="hl-row">
                    <span class="hl-k">Solução</span>
                    <p>{esc(h['solution'])}</p>
                  </div>
                  <div class="hl-row hl-outcome">
                    <span class="hl-k">Resultado</span>
                    <p>{esc(h['outcome'])}</p>
                  </div>
                </article>
                """
        )
    cols = max(1, min(3, len(cards)))
    body = f'<div class="hl-grid hl-cols-{cols}">{"".join(cards)}</div>'
    return slide_shell(body, eyebrow=ctx["eyebrow"], title=ctx["title"], brand=brand, period=period, index=index, total=total)


def _render_quality(
    ctx: dict[str, Any], data: dict[str, Any], brand: str, period: str, index: int, total: int
) -> str:
    donut = render_donut_svg(ctx["breakdown"])
    collab = ctx["collaboration"]
    collab_items = "".join(f'<li><span class="bullet-mark"></span><span>{esc(c)}</span></li>' for c in collab["highlights"])
    if not collab_items:
        collab_items = '<li><span class="bullet-mark"></span><span>Revisões contínuas de código focadas em estabilidade, padrões arquiteturais e isolamento multi-tenant.</span></li>'
    body = f"""
        <div class="split-2">
          <div class="card-panel">
            <div class="panel-heading">Composição das Entregas</div>
            {donut}
          </div>
          <div class="card-panel">
            <div class="panel-heading">Colaboração & Revisão de Código</div>
            <div class="collab-metrics">
              <div class="mini-stat">
                <div class="mini-val">{collab['prs_reviewed']}</div>
                <div class="mini-lbl">Code Reviews feitos</div>
              </div>
              <div class="mini-stat">
                <div class="mini-val">{collab['prs_merged']}</div>
                <div class="mini-lbl">PRs mergeadas</div>
              </div>
            </div>
            <ul class="exec-list compact-list">
              {collab_items}
            </ul>
          </div>
        </div>
        """
    return slide_shell(body, eyebrow=ctx["eyebrow"], title=ctx["title"], brand=brand, period=period, index=index, total=total)


def _render_hours(
    ctx: dict[str, Any], data: dict[str, Any], brand: str, period: str, index: int, total: int
) -> str:
    chart = render_hours_svg(ctx["effort_hours"])
    body = f'<div class="card-panel full-panel">{chart}</div>'
    return slide_shell(body, eyebrow=ctx["eyebrow"], title=ctx["title"], brand=brand, period=period, index=index, total=total)


def _render_challenges(
    ctx: dict[str, Any], data: dict[str, Any], brand: str, period: str, index: int, total: int
) -> str:
    rows = []
    for idx_c, c in enumerate(ctx["items"], start=1):
        rows.append(
            f"""
                <div class="challenge-row">
                  <div class="challenge-idx">{idx_c:02d}</div>
                  <div class="challenge-content">
                    <div class="challenge-title">{esc(c['title'])}</div>
                    <div class="challenge-mitigation"><strong>Mitigação / Ação:</strong> {esc(c['mitigation'])}</div>
                  </div>
                </div>
                """
        )
    body = f'<div class="challenge-list">{"".join(rows)}</div>'
    return slide_shell(body, eyebrow=ctx["eyebrow"], title=ctx["title"], brand=brand, period=period, index=index, total=total)


def _render_next_steps(
    ctx: dict[str, Any], data: dict[str, Any], brand: str, period: str, index: int, total: int
) -> str:
    step_rows = []
    for item in ctx["items"]:
        p_cls = PRIORITY_CLASSES.get(item["priority"].lower(), "prio-med")
        note_html = f'<div class="step-note">{esc(item["note"])}</div>' if item["note"] else ""
        step_rows.append(
            f"""
                <div class="step-item">
                  <span class="prio-badge {p_cls}">{esc(item['priority'])}</span>
                  <div class="step-body">
                    <div class="step-title">{esc(item['title'])}</div>
                    {note_html}
                  </div>
                </div>
                """
        )
    asks = ctx["asks"]
    if asks:
        ask_lis = "".join(f'<li><span class="bullet-mark"></span><span>{esc(a)}</span></li>' for a in asks)
        body = f"""
            <div class="split-next">
              <div class="card-panel">
                <div class="panel-heading">Prioridades do Próximo Mês</div>
                <div class="steps-list">{"".join(step_rows)}</div>
              </div>
              <div class="card-panel asks-panel">
                <div class="panel-heading">Alinhamentos com a Liderança</div>
                <ul class="exec-list compact-list">{ask_lis}</ul>
              </div>
            </div>
            """
    else:
        body = f"""
            <div class="card-panel full-panel">
              <div class="panel-heading">Prioridades do Próximo Mês</div>
              <div class="steps-list">{"".join(step_rows)}</div>
            </div>
            """
    return slide_shell(body, eyebrow=ctx["eyebrow"], title=ctx["title"], brand=brand, period=period, index=index, total=total)


SLIDE_RENDERERS: dict[str, SlideRenderer] = {
    "cover": _render_cover,
    "summary": _render_summary,
    "initiatives": _render_initiatives,
    "highlights": _render_highlights,
    "quality": _render_quality,
    "hours": _render_hours,
    "challenges": _render_challenges,
    "next_steps": _render_next_steps,
}


def render_slide_html(kind: str, ctx: dict[str, Any], data: dict[str, Any], index: int, total: int) -> str:
    """Render an individual slide into HTML using the registered renderer."""
    renderer = SLIDE_RENDERERS.get(kind)
    if renderer is None:
        raise ValueError(f"Tipo de slide desconhecido: {kind}")
    meta = data["meta"]
    brand = data["options"]["brand_name"]
    period = meta["period_label"] or meta["date_range"]
    return renderer(ctx, data, brand, period, index, total)


def render_html(data: dict[str, Any]) -> str:
    """Render the complete self-contained HTML5 presentation."""
    slides_spec = build_slides(data)
    total = len(slides_spec)
    slides_html = "\n".join(
        render_slide_html(kind, ctx, data, idx, total)
        for idx, (kind, ctx) in enumerate(slides_spec, start=1)
    )
    meta = data["meta"]
    theme = data["options"]["theme"]
    doc_title = f"{meta['title']} — {meta['period_label']}".strip(" —")
    deck_css = _load_asset("deck.css")
    deck_js = _load_asset("deck.js")

    return f"""<!DOCTYPE html>
<html lang="pt-BR" data-theme="{esc(theme)}">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{esc(doc_title)}</title>
  <style>
{deck_css}
  </style>
</head>
<body>
  <div class="stage-viewport">
    <div class="deck" id="deck">
      {slides_html}
    </div>
  </div>

  <nav class="hud" aria-label="Controles da apresentação">
    <button type="button" id="btnPrev" title="Anterior (←)">←</button>
    <span class="hud-counter" id="hudCounter">01 / {total:02d}</span>
    <button type="button" id="btnNext" title="Próximo (→)">→</button>
    <button type="button" id="btnGrid" title="Grade de slides (G)">Grade</button>
    <button type="button" id="btnTheme" title="Alternar tema (T)">Tema</button>
    <button type="button" id="btnFull" title="Tela cheia (F)">Tela Cheia</button>
    <button type="button" class="hud-primary" id="btnPdf" title="Exportar PDF (P)">Exportar PDF</button>
  </nav>

  <script>
{deck_js}
  </script>
</body>
</html>
"""

def find_headless_browser() -> str | None:
    """Locate a local Chromium-based browser for headless PDF printing."""
    for candidate in CHROME_CANDIDATES:
        if Path(candidate).is_file():
            return candidate
    for bin_name in CHROME_BIN_NAMES:
        found = shutil.which(bin_name)
        if found:
            return found
    return None


def export_pdf(html_path: Path, pdf_path: Path, browser_bin: str | None = None) -> tuple[bool, str]:
    """Export the generated HTML slide deck to a 16:9 PDF via headless Chromium."""
    browser = browser_bin or find_headless_browser()
    if not browser:
        return False, "Nenhum navegador Chrome/Brave/Chromium encontrado para exportação automática. Abra o HTML e clique em 'Exportar PDF' (Cmd+P)."

    pdf_path.parent.mkdir(parents=True, exist_ok=True)
    file_uri = html_path.resolve().as_uri()
    extra_flags = (
        ["--no-sandbox", "--disable-dev-shm-usage"]
        if (sys.platform.startswith("linux") or os.environ.get("CI"))
        else []
    )
    try:
        with tempfile.TemporaryDirectory(prefix="cg_deck_chrome_") as user_data_dir:
            cmd = [
                browser,
                "--headless=new",
                "--disable-gpu",
                *extra_flags,
                "--no-first-run",
                "--no-default-browser-check",
                "--no-pdf-header-footer",
                f"--user-data-dir={user_data_dir}",
                f"--print-to-pdf={pdf_path.resolve()}",
                file_uri,
            ]
            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=45, check=False)
    except (OSError, subprocess.TimeoutExpired) as exc:
        return False, f"Falha ao executar navegador headless ({exc}). Use 'Exportar PDF' direto no navegador."

    if proc.returncode == 0 and pdf_path.is_file() and pdf_path.stat().st_size > 0:
        return True, f"PDF exportado com sucesso em {pdf_path}"
    stderr_hint = (proc.stderr or "").strip().splitlines()[-1:] or ["erro desconhecido"]
    return False, f"Navegador retornou código {proc.returncode} ({stderr_hint[0]}). Use 'Exportar PDF' direto no navegador."


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Gera apresentação executiva HTML/PDF a partir de report-data.json.")
    parser.add_argument("input_json", type=Path, help="Caminho para report-data.json")
    parser.add_argument("--out-html", type=Path, default=None, help="Caminho de saída do HTML (padrão: apresentacao.html ao lado do JSON)")
    parser.add_argument("--out-pdf", type=Path, default=None, help="Caminho opcional de saída do PDF via headless Chrome/Brave")
    parser.add_argument("--include-hours", action="store_true", default=None, help="Força exibição do slide de distribuição de horas")
    parser.add_argument("--hide-hours", action="store_true", help="Força ocultação do slide de distribuição de horas")
    parser.add_argument("--theme", choices=["light", "dark"], default=None, help="Sobrescreve o tema da apresentação")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    if not args.input_json.is_file():
        print(f"Erro: arquivo não encontrado: {args.input_json}", file=sys.stderr)
        return 1

    try:
        raw = json.loads(args.input_json.read_text(encoding="utf-8"))
        cli_hours: bool | None = True if args.include_hours else (False if args.hide_hours else None)
        data = normalize_payload(raw, cli_include_hours=cli_hours, cli_theme=args.theme)
    except (json.JSONDecodeError, ValueError, TypeError) as exc:
        print(f"Erro ao validar payload JSON: {exc}", file=sys.stderr)
        return 1

    out_html = args.out_html or args.input_json.with_name("apresentacao.html")
    out_html.parent.mkdir(parents=True, exist_ok=True)
    html_output = render_html(data)
    out_html.write_text(html_output, encoding="utf-8")
    print(f"HTML gerado: {out_html} ({len(build_slides(data))} slides)")

    if args.out_pdf is not None:
        ok, msg = export_pdf(out_html, args.out_pdf)
        print(msg if ok else f"Aviso PDF: {msg}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
