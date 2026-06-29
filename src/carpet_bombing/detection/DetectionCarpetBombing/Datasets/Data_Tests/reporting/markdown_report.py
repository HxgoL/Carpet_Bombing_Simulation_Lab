"""Markdown rendering of already-computed facts, interpretations, and limits."""

from collections.abc import Mapping, Sequence

from .json_serializer import to_jsonable
from .markdown_format import bullet_list, markdown_table
from .markdown_input import MarkdownReportInput


def _archive_section(inventory: Mapping[str, object]) -> str:
    """Render usable member sizes, rows, and observed labels."""
    rows = [
        {
            "member": member["name"],
            "size": member["uncompressed_size"],
            "rows": member.get("row_count"),
            "labels": ", ".join(member.get("label_counts", {}).keys()),
        }
        for member in inventory["csv_members"]
    ]
    return "## 3. Contenu de l'archive\n" + markdown_table(rows)


def _schema_section(schema_mapping: Mapping[str, object]) -> str:
    """Render actual columns by semantic role."""
    rows = [
        {"semantic_role": role, "detected_column": column or "Indisponible"}
        for role, column in schema_mapping.items()
    ]
    return "## 6. Schema detecte\n" + markdown_table(rows)


def _cleaning_sections(
    general: Mapping[str, object],
    removed_columns: Sequence[Mapping[str, object]],
    filtered_rows: Mapping[str, object],
) -> str:
    """Render dimensions, column removals, and row-filter audit."""
    before = general["dimensions_before_cleaning"]
    after = general["dimensions_after_cleaning"]
    removed_rows = [
        {
            "column": item["name"],
            "reason": item["reason"],
            "dtype": item["dtype"],
            "missing_%": item["missing_percentage"],
        }
        for item in removed_columns
    ]
    filter_rows = [
        {"reason": reason, "rows": count}
        for reason, count in filtered_rows["by_reason"].items()
    ]
    return "\n\n".join(
        [
            f"## 8. Dimensions\nAvant nettoyage: {before['rows']} lignes x {before['columns']} colonnes. Apres nettoyage: {after['rows']} lignes x {after['columns']} colonnes.",
            "## 9. Colonnes supprimees\n" + markdown_table(removed_rows),
            "## 10. Lignes filtrees\n"
            + markdown_table(filter_rows)
            + f"\n\nValeurs infinies remplacees: {filtered_rows['infinite_values_replaced']}.",
        ]
    )


def _network_sections(statistics: Mapping[str, object]) -> str:
    """Render temporal, label, endpoint, port, and window facts."""
    temporal = statistics["temporal"]
    network = statistics["network"]
    labels = statistics["labels"]
    carpet = statistics["carpet_bombing"]
    label_rows = [
        {
            "label": label,
            "rows": count,
            "percentage": labels.get("sample_percentages", {}).get(label),
        }
        for label, count in labels.get("sample_counts", {}).items()
    ]
    window_rows = [
        {"window": window, **summary}
        for window, summary in carpet.get("windows", {}).items()
    ]
    return "\n\n".join(
        [
            f"## 11. Couverture temporelle\nMinimum: {to_jsonable(temporal.get('minimum_timestamp'))}; maximum: {to_jsonable(temporal.get('maximum_timestamp'))}; couverture: {temporal.get('coverage_seconds')} secondes; timestamps invalides: {temporal.get('invalid_timestamps')}; timestamps dupliques: {temporal.get('duplicate_timestamp_rows')}.",
            "## 12. Labels\n" + markdown_table(label_rows),
            "## 13. Sources\n"
            + bullet_list(
                [
                    f"Unique source IPs: {network.get('unique_source_ip', 'Indisponible')}",
                    f"Top sources: {network.get('top_source_ip', {})}",
                ]
            ),
            "## 14. Destinations\n"
            + bullet_list(
                [
                    f"Unique destination IPs: {network.get('unique_destination_ip', 'Indisponible')}",
                    f"Top destinations: {network.get('top_destination_ip', {})}",
                ]
            ),
            "## 15. Ports et protocoles\n"
            + bullet_list(
                [
                    f"Unique source ports: {network.get('unique_source_port', 'Indisponible')}",
                    f"Unique destination ports: {network.get('unique_destination_port', 'Indisponible')}",
                    f"Protocoles: {network.get('protocol_distribution', {})}",
                ]
            ),
            "## 16. Statistiques par fenetres\n" + markdown_table(window_rows),
        ]
    )


def _assessment_sections(statistics: Mapping[str, object]) -> str:
    """Render dispersion interpretation, limitations, status, and next checks."""
    carpet = statistics["carpet_bombing"]
    assessment = statistics["relevance_assessment"]
    return "\n\n".join(
        [
            "## 17. Dispersion observee\n"
            + bullet_list(
                [
                    "Les fenetres multi-destinations et leur diversite sont comptees ci-dessus.",
                    "Fan-out, fan-in, entropie et concentration quantifient la dispersion sans qualifier automatiquement une attaque.",
                ]
            ),
            f"## 18. Indicateurs carpet bombing\nSeuils exploratoires: {carpet.get('exploratory_thresholds', {})}.\n\nMetriques indisponibles: {carpet.get('unavailable_metrics', {}) or 'aucune'}.",
            "## 19. Limites de l'echantillon\n" + bullet_list(assessment["limitations"]),
            f"## 20. Conclusion argumentee\nStatut: **{assessment['status']}**.\n\n### Faits favorables\n{bullet_list(assessment['favorable_evidence'])}\n\n### Interpretation\n{assessment['conclusion']}\n\n### Colonnes absentes\n{bullet_list(assessment['missing_columns'])}",
            "## 21. Prochaines etapes recommandees\n"
            + bullet_list(assessment["recommended_next_checks"]),
        ]
    )


def build_markdown_report(
    report_input: MarkdownReportInput,
) -> str:
    """Compose the final report exclusively from precomputed output mappings."""
    sampling = report_input.statistics["sampling"]
    intro = "\n\n".join(
        [
            "# Rapport d'analyse CICDDoS2019",
            "## 1. Contexte\nAnalyse descriptive pour evaluer une etude carpet bombing. Aucun modele ni label artificiel n'est cree.",
            f"## 2. Dataset\nArchive lue sans extraction ni modification: `{report_input.archive_path}`.",
            _archive_section(report_input.inventory),
            "## 4. CSV selectionnes\n" + bullet_list([f"`{name}`" for name in report_input.selected_members]),
            f"## 5. Echantillonnage\nStrategie: `{sampling['strategy']}`; taille demandee: {sampling['requested_size']}; taille obtenue: {sampling['actual_size']}; random state: {report_input.random_state}.",
            _schema_section(report_input.schema_mapping),
            "## 7. Colonnes importantes\nLes noms proviennent des en-tetes reels apres retrait des espaces externes.",
        ]
    )
    epistemic = "\n\n".join(
        [
            "## Distinction epistemique",
            "- Faits observes: inventaire, schema, distributions, temps et cardinalites calcules.",
            "- Hypothese: une dispersion coordonnee peut etre compatible avec un motif carpet bombing.",
            "- Limite: ces metriques ne constituent pas une preuve et les labels sources ne codent pas carpet bombing.",
        ]
    )
    return "\n\n".join(
        [
            intro,
            _cleaning_sections(
                report_input.statistics["general"],
                report_input.removed_columns,
                report_input.filtered_rows,
            ),
            _network_sections(report_input.statistics),
            _assessment_sections(report_input.statistics),
            epistemic,
            "",
        ]
    )
