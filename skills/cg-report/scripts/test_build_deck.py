#!/usr/bin/env python3
"""Automated unit & smoke tests for `cg-report/scripts/build_deck.py`."""

from __future__ import annotations

import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
_SPEC = importlib.util.spec_from_file_location("build_deck", SCRIPT_DIR / "build_deck.py")
assert _SPEC is not None and _SPEC.loader is not None
build_deck = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(build_deck)


def sample_payload(*, include_hours: bool = False, extra_initiatives: int = 0) -> dict:
    initiatives = [
        {
            "epic_key": "SN-22",
            "name": "Gestão de Templates WhatsApp",
            "status": "Concluído",
            "impact": "Redução de atrito operacional na busca e diagnóstico de saúde de templates.",
            "deliveries": [
                {
                    "id": "SN-96",
                    "title": "Filtro por número, colunas de saúde e paginação",
                    "type": "feature",
                    "url": "https://cguru.atlassian.net/browse/SN-96",
                },
                {
                    "id": "SN-101",
                    "title": "Correção de paginação ao alternar filtros de status",
                    "type": "bug",
                },
            ],
        },
        {
            "epic_key": "TECH-40",
            "name": "Performance & Multi-Tenant",
            "status": "Em Progresso",
            "impact": "Menor consumo de memória e isolamento garantido em rotas de alto volume.",
            "deliveries": [
                {
                    "id": "TECH-412",
                    "title": "Projeção .only() nas consultas de listagem",
                    "type": "tech",
                }
            ],
        },
    ]

    for idx in range(extra_initiatives):
        initiatives.append(
            {
                "epic_key": f"EPIC-{idx + 1}",
                "name": f"Iniciativa Extra {idx + 1}",
                "status": "Concluído",
                "impact": f"Impacto da iniciativa extra {idx + 1}.",
                "deliveries": [{"id": f"CG-{idx + 1}", "title": "Entrega", "type": "feature"}],
            }
        )

    return {
        "meta": {
            "title": "Resumo Mensal de Entregas",
            "period_label": "Novembro 2026",
            "date_range": "2026-11-01 a 2026-11-30",
            "author": "Evandro Ribeiro",
            "role_or_squad": "Engenharia de Software • ChatGuru",
            "scope": "individual",
            "tagline": "Evolução de templates, estabilidade em produção e aceleração do time em Code Reviews.",
        },
        "options": {
            "include_hours": include_hours,
            "theme": "light",
        },
        "kpis": [
            {"label": "Entregas Concluídas", "value": "12", "detail": "cards finalizados", "accent": "primary"},
            {"label": "PRs Mergeadas", "value": "16", "detail": "em cg-platform", "accent": "success"},
            {"label": "Code Reviews", "value": "14", "detail": "PRs do time revisadas", "accent": "info"},
            {"label": "Estabilidade", "value": "5", "detail": "bugs corrigidos", "accent": "warning"},
        ],
        "executive_summary": [
            "Conclusão da entrega de filtros, saúde e paginação em Templates WhatsApp (SN-22).",
            "Redução de latência em listagens críticas com projeção MongoEngine e revisão de índices.",
            "Forte apoio colaborativo com 14 PRs revisadas focadas em isolamento multi-tenant.",
        ],
        "initiatives": initiatives,
        "highlights": [
            {
                "tag": "Produto",
                "title": "Diagnóstico de Saúde de Templates",
                "problem": "Operadores precisavam inspecionar templates um a um para detectar bloqueios.",
                "solution": "Nova listagem com filtro por número, colunas de status e paginação server-side.",
                "outcome": "Diagnóstico em segundos e menos tickets de suporte recorrentes.",
            }
        ],
        "breakdown": {"feature": 6, "bug": 4, "tech": 2},
        "collaboration": {
            "prs_reviewed": 14,
            "prs_merged": 16,
            "highlights": ["Revisões focadas em /tenant-scope e prevenção de vazamento de PII em logs."],
        },
        "effort_hours": [
            {"category": "Templates WhatsApp (SN-22)", "hours": 64.5},
            {"category": "Performance & Sustentação", "hours": 32.0},
            {"category": "Code Reviews & Alinhamentos", "hours": 18.5},
        ],
        "challenges": [
            {
                "title": "Dependência de homologação externa",
                "mitigation": "Feature flag e roteiro automatizado de QA para desbloquear entregas paralelas.",
            }
        ],
        "next_steps": [
            {"title": "Concluir homologação final de SN-22", "priority": "Alta", "note": "Acompanhamento com QA"},
            {"title": "Expandir cobertura de testes automatizados", "priority": "Média", "note": "Foco em API v1"},
        ],
        "leadership_asks": ["Validar priorização dos cards de observabilidade para o próximo ciclo."],
    }


class TestBuildDeck(unittest.TestCase):
    def test_hours_hidden_by_default(self) -> None:
        data = build_deck.normalize_payload(sample_payload(include_hours=False))
        slides = build_deck.build_slides(data)
        kinds = [k for k, _ in slides]
        self.assertNotIn("hours", kinds)
        html_out = build_deck.render_html(data)
        self.assertNotIn("Distribuição de Esforço no Período", html_out)
        self.assertIn("Resumo Mensal de Entregas", html_out)

    def test_hours_rendered_when_enabled(self) -> None:
        data = build_deck.normalize_payload(sample_payload(include_hours=True))
        slides = build_deck.build_slides(data)
        kinds = [k for k, _ in slides]
        self.assertIn("hours", kinds)
        html_out = build_deck.render_html(data)
        self.assertIn("Distribuição de Esforço no Período", html_out)
        self.assertIn("115h", html_out)

    def test_cli_flag_overrides_hours(self) -> None:
        data = build_deck.normalize_payload(sample_payload(include_hours=False), cli_include_hours=True)
        self.assertTrue(data["options"]["include_hours"])

    def test_initiatives_auto_pagination(self) -> None:
        # 2 base + 4 extra = 6 initiatives -> 2 slides (4 + 2)
        data = build_deck.normalize_payload(sample_payload(extra_initiatives=4))
        slides = build_deck.build_slides(data)
        init_slides = [ctx for kind, ctx in slides if kind == "initiatives"]
        self.assertEqual(len(init_slides), 2)
        self.assertIn("(1/2)", init_slides[0]["title"])
        self.assertIn("(2/2)", init_slides[1]["title"])

    def test_xss_escaping_and_unsafe_urls_blocked(self) -> None:
        payload = sample_payload()
        payload["meta"]["author"] = '<script>alert("xss")</script>'
        payload["initiatives"][0]["deliveries"][0]["url"] = "javascript:alert(1)"
        data = build_deck.normalize_payload(payload)
        html_out = build_deck.render_html(data)
        self.assertNotIn("<script>alert", html_out)
        self.assertIn("&lt;script&gt;alert(&quot;xss&quot;)&lt;/script&gt;", html_out)
        self.assertNotIn("javascript:alert", html_out)

    def test_optional_empty_sections_omitted(self) -> None:
        payload = sample_payload()
        payload["highlights"] = []
        payload["challenges"] = []
        payload["next_steps"] = []
        payload["leadership_asks"] = []
        data = build_deck.normalize_payload(payload)
        kinds = [k for k, _ in build_deck.build_slides(data)]
        self.assertNotIn("highlights", kinds)
        self.assertNotIn("challenges", kinds)
        self.assertNotIn("next_steps", kinds)

    def test_assets_embedded_without_fstring_brace_artifacts(self) -> None:
        data = build_deck.normalize_payload(sample_payload())
        html_out = build_deck.render_html(data)
        self.assertIn(":root {", html_out)
        self.assertIn("function fitStage() {", html_out)
        self.assertNotIn("{{", html_out)
        self.assertNotIn("}}", html_out)

    def test_unknown_slide_kind_raises(self) -> None:
        data = build_deck.normalize_payload(sample_payload())
        with self.assertRaises(ValueError):
            build_deck.render_slide_html("unknown_kind", {}, data, 1, 1)

    def test_cli_end_to_end_html_and_pdf(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            json_path = tmp_dir / "report-data.json"
            html_path = tmp_dir / "apresentacao.html"
            pdf_path = tmp_dir / "apresentacao.pdf"
            json_path.write_text(json.dumps(sample_payload(include_hours=False), ensure_ascii=False), encoding="utf-8")

            rc = build_deck.main([str(json_path), "--out-html", str(html_path), "--out-pdf", str(pdf_path)])
            self.assertEqual(rc, 0)
            self.assertTrue(html_path.is_file())
            self.assertGreater(html_path.stat().st_size, 5000)

            if build_deck.find_headless_browser():
                self.assertTrue(pdf_path.is_file())
                header = pdf_path.read_bytes()[:5]
                self.assertEqual(header, b"%PDF-")
                self.assertGreater(pdf_path.stat().st_size, 10000)


if __name__ == "__main__":
    unittest.main()
