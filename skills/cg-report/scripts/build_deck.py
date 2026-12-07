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
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any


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
        raise ValueError("Payload JSON deve ser um objeto na raiz.")

    meta_in = raw.get("meta")
    if not isinstance(meta_in, dict):
        raise ValueError("Campo obrigatório 'meta' ausente ou inválido.")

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


def render_slide_html(kind: str, ctx: dict[str, Any], data: dict[str, Any], index: int, total: int) -> str:
    """Render an individual slide into HTML."""
    meta = data["meta"]
    brand = data["options"]["brand_name"]
    period = meta["period_label"] or meta["date_range"]

    if kind == "cover":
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

    if kind == "summary":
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

    if kind == "initiatives":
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

    if kind == "highlights":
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

    if kind == "quality":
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

    if kind == "hours":
        chart = render_hours_svg(ctx["effort_hours"])
        body = f'<div class="card-panel full-panel">{chart}</div>'
        return slide_shell(body, eyebrow=ctx["eyebrow"], title=ctx["title"], brand=brand, period=period, index=index, total=total)

    if kind == "challenges":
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

    if kind == "next_steps":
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

    raise ValueError(f"Tipo de slide desconhecido: {kind}")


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

    return f"""<!DOCTYPE html>
<html lang="pt-BR" data-theme="{esc(theme)}">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{esc(doc_title)}</title>
  <style>
    :root {{
      --bg: #F4F7FA;
      --surface: #FFFFFF;
      --surface-subtle: #F8FAFC;
      --border: #E2E8F0;
      --text: #0F172A;
      --text-muted: #475569;
      --text-soft: #64748B;
      --primary: #059669;
      --primary-soft: #ECFDF5;
      --info: #0284C7;
      --info-soft: #F0F9FF;
      --warning: #D97706;
      --warning-soft: #FFFBEB;
      --danger: #DC2626;
      --danger-soft: #FEF2F2;
      --shadow: 0 18px 45px rgba(15, 23, 42, 0.14);
      --card-shadow: 0 2px 10px rgba(15, 23, 42, 0.04);
      --viewport-bg: #111827;
    }}

    html[data-theme="dark"] {{
      --bg: #0B1120;
      --surface: #111C30;
      --surface-subtle: #162238;
      --border: #233350;
      --text: #F1F5F9;
      --text-muted: #CBD5E1;
      --text-soft: #94A3B8;
      --primary: #34D399;
      --primary-soft: rgba(16, 185, 129, 0.14);
      --info: #38BDF8;
      --info-soft: rgba(56, 189, 248, 0.14);
      --warning: #FBBF24;
      --warning-soft: rgba(251, 191, 36, 0.14);
      --danger: #F87171;
      --danger-soft: rgba(248, 113, 113, 0.14);
      --shadow: 0 22px 55px rgba(0, 0, 0, 0.55);
      --card-shadow: 0 2px 12px rgba(0, 0, 0, 0.25);
      --viewport-bg: #050810;
    }}

    * {{ box-sizing: border-box; margin: 0; padding: 0; }}

    body {{
      font-family: "Inter", -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
      background: var(--viewport-bg);
      color: var(--text);
      overflow: hidden;
      height: 100vh;
      width: 100vw;
      -webkit-font-smoothing: antialiased;
    }}

    .stage-viewport {{
      width: 100vw;
      height: 100vh;
      display: flex;
      align-items: center;
      justify-content: center;
      position: relative;
      overflow: hidden;
    }}

    .deck {{
      width: 1280px;
      height: 720px;
      position: relative;
      transform-origin: center center;
    }}

    .slide {{
      width: 1280px;
      height: 720px;
      background: var(--bg);
      color: var(--text);
      position: absolute;
      inset: 0;
      border-radius: 12px;
      box-shadow: var(--shadow);
      padding: 44px 56px 36px;
      display: none;
      flex-direction: column;
      justify-content: space-between;
      overflow: hidden;
    }}

    .slide.active {{ display: flex; }}

    /* Cover slide */
    .slide-cover {{
      background: linear-gradient(135deg, #071923 0%, #0D353A 55%, #0B534B 100%);
      color: #F8FAFC;
      padding: 56px 68px;
      justify-content: space-between;
    }}

    .cover-ornament {{
      position: absolute;
      right: -40px;
      top: -40px;
      width: 640px;
      height: 640px;
      pointer-events: none;
    }}

    .cover-top, .cover-main, .cover-bottom {{
      position: relative;
      z-index: 2;
    }}

    .cover-top {{
      display: flex;
      justify-content: space-between;
      align-items: center;
    }}

    .cover-brand {{
      font-size: 18px;
      font-weight: 700;
      letter-spacing: 0.06em;
      text-transform: uppercase;
      color: #34D399;
    }}

    .cover-badge {{
      padding: 7px 16px;
      border-radius: 999px;
      font-size: 13px;
      font-weight: 600;
      background: rgba(255, 255, 255, 0.10);
      border: 1px solid rgba(255, 255, 255, 0.18);
      color: #E2E8F0;
    }}

    .cover-main {{
      max-width: 920px;
    }}

    .cover-period {{
      font-size: 20px;
      font-weight: 600;
      color: #6EE7B7;
      margin-bottom: 14px;
      letter-spacing: 0.02em;
    }}

    .cover-title {{
      font-size: 56px;
      font-weight: 800;
      line-height: 1.08;
      letter-spacing: -0.025em;
      color: #FFFFFF;
      margin-bottom: 20px;
    }}

    .cover-tagline {{
      font-size: 22px;
      line-height: 1.45;
      color: #CBD5E1;
      max-width: 780px;
      font-weight: 400;
    }}

    .cover-bottom {{
      display: flex;
      justify-content: space-between;
      align-items: flex-end;
      padding-top: 24px;
      border-top: 1px solid rgba(255, 255, 255, 0.14);
    }}

    .cover-author {{
      font-size: 20px;
      font-weight: 700;
      color: #FFFFFF;
    }}

    .cover-role {{
      font-size: 15px;
      color: #94A3B8;
      margin-top: 4px;
    }}

    .cover-meta-sep {{
      margin: 0 8px;
      opacity: 0.5;
    }}

    .cover-count {{
      font-size: 14px;
      font-weight: 600;
      font-variant-numeric: tabular-nums;
      color: rgba(255, 255, 255, 0.65);
    }}

    /* Standard slide header & footer */
    .slide-header {{
      display: flex;
      justify-content: space-between;
      align-items: flex-start;
      margin-bottom: 24px;
      padding-bottom: 14px;
      border-bottom: 1px solid var(--border);
    }}

    .eyebrow {{
      font-size: 12px;
      font-weight: 700;
      text-transform: uppercase;
      letter-spacing: 0.1em;
      color: var(--primary);
      margin-bottom: 4px;
    }}

    .slide-title {{
      font-size: 30px;
      font-weight: 800;
      letter-spacing: -0.02em;
      color: var(--text);
    }}

    .header-pill {{
      font-size: 13px;
      font-weight: 600;
      padding: 6px 14px;
      border-radius: 999px;
      background: var(--surface);
      border: 1px solid var(--border);
      color: var(--text-muted);
      white-space: nowrap;
    }}

    .slide-body {{
      flex: 1;
      display: flex;
      flex-direction: column;
      gap: 20px;
      min-height: 0;
    }}

    .slide-footer {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      padding-top: 14px;
      margin-top: 12px;
      border-top: 1px solid var(--border);
      font-size: 12px;
      color: var(--text-soft);
      font-variant-numeric: tabular-nums;
    }}

    /* KPIs & Executive Summary */
    .kpi-grid {{
      display: grid;
      gap: 18px;
    }}
    .kpi-cols-1 {{ grid-template-columns: 1fr; }}
    .kpi-cols-2 {{ grid-template-columns: repeat(2, 1fr); }}
    .kpi-cols-3 {{ grid-template-columns: repeat(3, 1fr); }}
    .kpi-cols-4 {{ grid-template-columns: repeat(4, 1fr); }}

    .kpi-card {{
      background: var(--surface);
      border: 1px solid var(--border);
      border-top: 4px solid var(--primary);
      border-radius: 12px;
      padding: 20px 22px;
      box-shadow: var(--card-shadow);
    }}
    .kpi-card.accent-success {{ border-top-color: #10B981; }}
    .kpi-card.accent-info {{ border-top-color: var(--info); }}
    .kpi-card.accent-warning {{ border-top-color: var(--warning); }}
    .kpi-card.accent-neutral {{ border-top-color: var(--text-soft); }}

    .kpi-label {{
      font-size: 13px;
      font-weight: 600;
      color: var(--text-muted);
      text-transform: uppercase;
      letter-spacing: 0.04em;
    }}

    .kpi-value {{
      font-size: 42px;
      font-weight: 800;
      line-height: 1.1;
      margin: 8px 0 4px;
      font-variant-numeric: tabular-nums;
      color: var(--text);
    }}

    .kpi-detail {{
      font-size: 13px;
      color: var(--text-soft);
    }}

    .summary-panel, .card-panel {{
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 12px;
      padding: 24px 28px;
      box-shadow: var(--card-shadow);
      flex: 1;
      display: flex;
      flex-direction: column;
    }}

    .panel-heading {{
      font-size: 15px;
      font-weight: 700;
      text-transform: uppercase;
      letter-spacing: 0.06em;
      color: var(--text-muted);
      margin-bottom: 16px;
    }}

    .exec-list {{
      list-style: none;
      display: flex;
      flex-direction: column;
      gap: 14px;
    }}

    .exec-list li {{
      display: flex;
      align-items: flex-start;
      gap: 12px;
      font-size: 17px;
      line-height: 1.45;
      color: var(--text);
    }}

    .compact-list li {{
      font-size: 15px;
      gap: 10px;
    }}

    .bullet-mark {{
      width: 9px;
      height: 9px;
      border-radius: 50%;
      background: var(--primary);
      margin-top: 8px;
      flex-shrink: 0;
    }}

    /* Initiatives grid */
    .init-grid {{
      display: grid;
      gap: 18px;
      flex: 1;
    }}
    .init-grid-1 {{ grid-template-columns: 1fr; }}
    .init-grid-2 {{ grid-template-columns: repeat(2, 1fr); grid-auto-rows: 1fr; }}

    .init-card {{
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 12px;
      padding: 18px 22px;
      box-shadow: var(--card-shadow);
      display: flex;
      flex-direction: column;
      gap: 10px;
      overflow: hidden;
    }}

    .init-top {{
      display: flex;
      justify-content: space-between;
      align-items: flex-start;
      gap: 10px;
    }}

    .init-title-wrap {{
      display: flex;
      align-items: center;
      gap: 8px;
      flex-wrap: wrap;
    }}

    .epic-tag {{
      font-size: 11px;
      font-weight: 700;
      padding: 3px 8px;
      border-radius: 6px;
      background: var(--primary-soft);
      color: var(--primary);
      font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
    }}

    .init-name {{
      font-size: 18px;
      font-weight: 700;
      color: var(--text);
    }}

    .status-pill {{
      font-size: 11px;
      font-weight: 700;
      padding: 4px 10px;
      border-radius: 999px;
      background: var(--surface-subtle);
      border: 1px solid var(--border);
      color: var(--text-muted);
      white-space: nowrap;
    }}

    .init-impact {{
      font-size: 14px;
      line-height: 1.4;
      color: var(--text-muted);
    }}

    .deliv-list {{
      list-style: none;
      display: flex;
      flex-direction: column;
      gap: 6px;
      margin-top: 2px;
    }}

    .deliv-list li {{
      display: flex;
      align-items: baseline;
      gap: 8px;
      font-size: 13px;
      line-height: 1.35;
      color: var(--text);
    }}

    .deliv-text a {{
      color: inherit;
      text-decoration: none;
      border-bottom: 1px dotted var(--border);
    }}

    .type-badge {{
      font-size: 10px;
      font-weight: 700;
      text-transform: uppercase;
      padding: 2px 7px;
      border-radius: 4px;
      flex-shrink: 0;
    }}
    .badge-feature {{ background: var(--primary-soft); color: var(--primary); }}
    .badge-bug {{ background: var(--warning-soft); color: var(--warning); }}
    .badge-tech {{ background: var(--info-soft); color: var(--info); }}

    /* Highlights (Problem -> Solution -> Outcome) */
    .hl-grid {{
      display: grid;
      gap: 20px;
      flex: 1;
    }}
    .hl-cols-1 {{ grid-template-columns: 1fr; }}
    .hl-cols-2 {{ grid-template-columns: repeat(2, 1fr); }}
    .hl-cols-3 {{ grid-template-columns: repeat(3, 1fr); }}

    .hl-card {{
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 12px;
      padding: 22px 24px;
      box-shadow: var(--card-shadow);
      display: flex;
      flex-direction: column;
      gap: 12px;
    }}

    .hl-tag {{
      align-self: flex-start;
      font-size: 11px;
      font-weight: 700;
      text-transform: uppercase;
      letter-spacing: 0.06em;
      padding: 4px 10px;
      border-radius: 999px;
      background: var(--primary-soft);
      color: var(--primary);
    }}

    .hl-title {{
      font-size: 19px;
      font-weight: 800;
      line-height: 1.25;
      color: var(--text);
    }}

    .hl-row {{
      display: flex;
      flex-direction: column;
      gap: 3px;
      font-size: 14px;
      line-height: 1.4;
      color: var(--text-muted);
    }}

    .hl-k {{
      font-size: 11px;
      font-weight: 700;
      text-transform: uppercase;
      letter-spacing: 0.06em;
      color: var(--text-soft);
    }}

    .hl-outcome {{
      margin-top: auto;
      padding: 12px 14px;
      border-radius: 8px;
      background: var(--primary-soft);
      color: var(--text);
    }}
    .hl-outcome .hl-k {{ color: var(--primary); }}

    /* Quality & Collaboration */
    .split-2 {{
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 22px;
      flex: 1;
    }}

    .donut-wrap {{
      display: flex;
      align-items: center;
      justify-content: center;
      gap: 28px;
      flex: 1;
    }}

    .donut-total {{
      font-size: 38px;
      font-weight: 800;
      fill: var(--text);
      font-variant-numeric: tabular-nums;
    }}

    .donut-sub {{
      font-size: 13px;
      font-weight: 600;
      fill: var(--text-soft);
      text-transform: uppercase;
      letter-spacing: 0.06em;
    }}

    .donut-legend {{
      display: flex;
      flex-direction: column;
      gap: 14px;
      min-width: 220px;
    }}

    .legend-row {{
      display: flex;
      align-items: center;
      gap: 10px;
      font-size: 15px;
    }}

    .legend-dot {{
      width: 12px;
      height: 12px;
      border-radius: 3px;
      flex-shrink: 0;
    }}

    .legend-label {{
      color: var(--text-muted);
      flex: 1;
    }}

    .legend-val {{
      font-weight: 700;
      font-variant-numeric: tabular-nums;
      color: var(--text);
    }}
    .legend-val small {{
      color: var(--text-soft);
      font-weight: 500;
    }}

    .collab-metrics {{
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 14px;
      margin-bottom: 18px;
    }}

    .mini-stat {{
      background: var(--surface-subtle);
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 14px 18px;
    }}

    .mini-val {{
      font-size: 32px;
      font-weight: 800;
      color: var(--primary);
      font-variant-numeric: tabular-nums;
    }}

    .mini-lbl {{
      font-size: 13px;
      color: var(--text-muted);
      margin-top: 2px;
    }}

    /* Effort Hours Chart */
    .hours-chart {{
      display: flex;
      flex-direction: column;
      gap: 20px;
      flex: 1;
    }}

    .hours-total-pill {{
      align-self: flex-start;
      padding: 8px 16px;
      border-radius: 999px;
      background: var(--primary-soft);
      color: var(--primary);
      font-size: 15px;
    }}

    .bars-list {{
      display: flex;
      flex-direction: column;
      gap: 16px;
      flex: 1;
      justify-content: center;
    }}

    .bar-row {{
      display: flex;
      flex-direction: column;
      gap: 6px;
    }}

    .bar-meta {{
      display: flex;
      justify-content: space-between;
      font-size: 15px;
    }}

    .bar-cat {{
      font-weight: 600;
      color: var(--text);
    }}

    .bar-num {{
      font-weight: 700;
      font-variant-numeric: tabular-nums;
      color: var(--text);
    }}
    .bar-num small {{ color: var(--text-soft); font-weight: 500; }}

    .bar-track {{
      height: 16px;
      border-radius: 999px;
      background: var(--surface-subtle);
      border: 1px solid var(--border);
      overflow: hidden;
    }}

    .bar-fill {{
      height: 100%;
      border-radius: 999px;
    }}

    /* Challenges */
    .challenge-list {{
      display: flex;
      flex-direction: column;
      gap: 14px;
      flex: 1;
    }}

    .challenge-row {{
      display: flex;
      gap: 18px;
      align-items: flex-start;
      background: var(--surface);
      border: 1px solid var(--border);
      border-left: 4px solid var(--warning);
      border-radius: 10px;
      padding: 18px 22px;
      box-shadow: var(--card-shadow);
    }}

    .challenge-idx {{
      font-size: 20px;
      font-weight: 800;
      color: var(--warning);
      font-variant-numeric: tabular-nums;
      line-height: 1.2;
    }}

    .challenge-title {{
      font-size: 17px;
      font-weight: 700;
      color: var(--text);
      margin-bottom: 4px;
    }}

    .challenge-mitigation {{
      font-size: 15px;
      line-height: 1.45;
      color: var(--text-muted);
    }}

    /* Next Steps */
    .split-next {{
      display: grid;
      grid-template-columns: 1.45fr 1fr;
      gap: 22px;
      flex: 1;
    }}

    .asks-panel {{
      border-top: 4px solid var(--info);
    }}

    .steps-list {{
      display: flex;
      flex-direction: column;
      gap: 14px;
    }}

    .step-item {{
      display: flex;
      align-items: flex-start;
      gap: 14px;
      padding: 12px 14px;
      border-radius: 10px;
      background: var(--surface-subtle);
      border: 1px solid var(--border);
    }}

    .prio-badge {{
      font-size: 11px;
      font-weight: 700;
      text-transform: uppercase;
      padding: 4px 10px;
      border-radius: 6px;
      min-width: 62px;
      text-align: center;
      margin-top: 2px;
    }}
    .prio-high {{ background: var(--danger-soft); color: var(--danger); }}
    .prio-med {{ background: var(--warning-soft); color: var(--warning); }}
    .prio-low {{ background: var(--info-soft); color: var(--info); }}

    .step-title {{
      font-size: 16px;
      font-weight: 700;
      color: var(--text);
    }}

    .step-note {{
      font-size: 14px;
      color: var(--text-muted);
      margin-top: 2px;
    }}

    /* HUD Controls (hidden in print) */
    .hud {{
      position: fixed;
      bottom: 18px;
      left: 50%;
      transform: translateX(-50%);
      display: flex;
      align-items: center;
      gap: 8px;
      padding: 8px 14px;
      border-radius: 999px;
      background: rgba(15, 23, 42, 0.88);
      backdrop-filter: blur(8px);
      border: 1px solid rgba(255, 255, 255, 0.14);
      color: #F8FAFC;
      z-index: 50;
      font-size: 13px;
    }}

    .hud button {{
      background: rgba(255, 255, 255, 0.08);
      color: #F8FAFC;
      border: 1px solid rgba(255, 255, 255, 0.14);
      border-radius: 999px;
      padding: 6px 12px;
      font-size: 12px;
      font-weight: 600;
      cursor: pointer;
      transition: background 0.15s ease;
    }}

    .hud button:hover {{
      background: rgba(255, 255, 255, 0.18);
    }}

    .hud button.hud-primary {{
      background: #059669;
      border-color: #10B981;
    }}

    .hud-counter {{
      font-variant-numeric: tabular-nums;
      padding: 0 8px;
      color: #CBD5E1;
      font-weight: 600;
    }}

    /* Grid Overview Mode */
    body.overview-mode {{
      overflow: auto;
      background: #0F172A;
    }}

    body.overview-mode .stage-viewport {{
      display: block;
      height: auto;
      padding: 36px 36px 96px;
    }}

    body.overview-mode .deck {{
      width: auto;
      height: auto;
      transform: none !important;
      display: grid;
      grid-template-columns: repeat(auto-fill, minmax(420px, 1fr));
      gap: 24px;
    }}

    body.overview-mode .slide {{
      display: flex;
      position: relative;
      zoom: 0.34;
      cursor: pointer;
      outline: 4px solid transparent;
    }}

    body.overview-mode .slide.active {{
      outline-color: #10B981;
    }}

    /* Print / Headless PDF 16:9 widescreen rules */
    @page {{
      size: 1280px 720px;
      margin: 0;
    }}

    @media print {{
      * {{
        -webkit-print-color-adjust: exact !important;
        print-color-adjust: exact !important;
      }}
      html, body {{
        width: 1280px;
        height: auto;
        overflow: visible !important;
        background: #FFFFFF !important;
      }}
      .stage-viewport {{
        display: block !important;
        width: 1280px;
        height: auto;
        overflow: visible !important;
        padding: 0 !important;
      }}
      .deck {{
        width: 1280px !important;
        height: auto !important;
        transform: none !important;
        display: block !important;
      }}
      .slide {{
        display: flex !important;
        position: relative !important;
        width: 1280px !important;
        height: 720px !important;
        border-radius: 0 !important;
        box-shadow: none !important;
        zoom: 1 !important;
        break-after: page;
        page-break-after: always;
      }}
      .slide:last-child {{
        break-after: auto;
        page-break-after: auto;
      }}
      .hud {{
        display: none !important;
      }}
    }}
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
    (() => {{
      const slides = Array.from(document.querySelectorAll('.slide'));
      const deck = document.getElementById('deck');
      const counter = document.getElementById('hudCounter');
      let current = 0;

      function fitStage() {{
        if (document.body.classList.contains('overview-mode')) return;
        const pad = 40;
        const scaleX = (window.innerWidth - pad) / 1280;
        const scaleY = (window.innerHeight - pad - 48) / 720;
        const scale = Math.max(0.2, Math.min(scaleX, scaleY, 1.35));
        deck.style.transform = `scale(${{scale}})`;
      }}

      function show(idx) {{
        current = Math.max(0, Math.min(slides.length - 1, idx));
        slides.forEach((s, i) => s.classList.toggle('active', i === current));
        counter.textContent = `${{String(current + 1).padStart(2, '0')}} / ${{String(slides.length).padStart(2, '0')}}`;
      }}

      function toggleOverview() {{
        document.body.classList.toggle('overview-mode');
        if (!document.body.classList.contains('overview-mode')) {{
          fitStage();
        }}
      }}

      function toggleTheme() {{
        const htmlEl = document.documentElement;
        htmlEl.dataset.theme = htmlEl.dataset.theme === 'dark' ? 'light' : 'dark';
      }}

      function toggleFullscreen() {{
        if (!document.fullscreenElement) {{
          document.documentElement.requestFullscreen?.();
        }} else {{
          document.exitFullscreen?.();
        }}
      }}

      slides.forEach((s, i) => {{
        s.addEventListener('click', () => {{
          if (document.body.classList.contains('overview-mode')) {{
            show(i);
            toggleOverview();
          }}
        }});
      }});

      document.getElementById('btnPrev').addEventListener('click', () => show(current - 1));
      document.getElementById('btnNext').addEventListener('click', () => show(current + 1));
      document.getElementById('btnGrid').addEventListener('click', toggleOverview);
      document.getElementById('btnTheme').addEventListener('click', toggleTheme);
      document.getElementById('btnFull').addEventListener('click', toggleFullscreen);
      document.getElementById('btnPdf').addEventListener('click', () => window.print());

      document.addEventListener('keydown', (e) => {{
        if (e.key === 'ArrowRight' || e.key === ' ' || e.key === 'PageDown') {{
          e.preventDefault();
          show(current + 1);
        }} else if (e.key === 'ArrowLeft' || e.key === 'PageUp') {{
          e.preventDefault();
          show(current - 1);
        }} else if (e.key === 'Home') {{
          show(0);
        }} else if (e.key === 'End') {{
          show(slides.length - 1);
        }} else if (e.key === 'g' || e.key === 'G') {{
          toggleOverview();
        }} else if (e.key === 't' || e.key === 'T') {{
          toggleTheme();
        }} else if (e.key === 'f' || e.key === 'F') {{
          toggleFullscreen();
        }} else if (e.key === 'p' || e.key === 'P') {{
          e.preventDefault();
          window.print();
        }} else if (e.key === 'Escape' && document.body.classList.contains('overview-mode')) {{
          toggleOverview();
        }}
      }});

      window.addEventListener('resize', fitStage);
      show(0);
      fitStage();
    }})();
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
    cmd = [
        browser,
        "--headless=new",
        "--disable-gpu",
        "--no-first-run",
        "--no-default-browser-check",
        "--no-pdf-header-footer",
        f"--print-to-pdf={pdf_path.resolve()}",
        file_uri,
    ]
    try:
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
    except (json.JSONDecodeError, ValueError) as exc:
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
