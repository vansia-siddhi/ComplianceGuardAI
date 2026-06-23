import json
from datetime import datetime
import logging
import os

logger = logging.getLogger(__name__)

class ReportGenerator:
    """Generate compliance reports - FIXED PDF OVERLAP"""

    def generate_scan_report(self, scan_results):
        """Generate a detailed scan report"""
        report = {
            'title': 'Compliance Scan Report',
            'url': scan_results.get('url', ''),
            'scan_id': scan_results.get('scan_id', ''),
            'timestamp': scan_results.get('timestamp', datetime.now().isoformat()),
            'overall_score': scan_results.get('overall_score', 0),
            'summary': self._generate_summary(scan_results),
            'categories': scan_results.get('categories', {}),
            'issues': scan_results.get('issues', []),
            'recommendations': scan_results.get('recommendations', []),
            'status': scan_results.get('status', 'completed'),
            'total_issues': scan_results.get('total_issues', 0),
            'high_priority': scan_results.get('high_priority', 0),
            'medium_priority': scan_results.get('medium_priority', 0),
            'low_priority': scan_results.get('low_priority', 0)
        }

        return report

    def _generate_summary(self, scan_results):
        """Generate a summary of the scan"""
        categories = scan_results.get('categories', {})

        summary = {
            'total_issues': scan_results.get('total_issues', 0),
            'high_priority_issues': scan_results.get('high_priority', 0),
            'medium_priority_issues': scan_results.get('medium_priority', 0),
            'low_priority_issues': scan_results.get('low_priority', 0),
            'category_scores': {}
        }

        for cat_name, cat_data in categories.items():
            if isinstance(cat_data, dict):
                score = cat_data.get('score', 0)
                summary['category_scores'][cat_name] = score

        return summary

    def export_pdf(self, report_data, filepath):
        """Export report as PDF - FIXED OVERLAP"""
        try:
            from reportlab.lib.pagesizes import letter
            from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
            from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
            from reportlab.lib import colors
            from reportlab.lib.units import inch
            from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT

            doc = SimpleDocTemplate(
                filepath,
                pagesize=letter,
                rightMargin=72,
                leftMargin=72,
                topMargin=72,
                bottomMargin=72
            )

            styles = getSampleStyleSheet()
            story = []

            # Title
            title_style = ParagraphStyle(
                'CustomTitle',
                parent=styles['Heading1'],
                fontSize=24,
                textColor=colors.HexColor('#2c3e50'),
                alignment=TA_CENTER,
                spaceAfter=30,
                fontName='Helvetica-Bold'
            )
            story.append(Paragraph('ComplianceGuard AI Report', title_style))
            story.append(Spacer(1, 10))

            # Metadata
            meta_style = ParagraphStyle(
                'MetaStyle',
                parent=styles['Normal'],
                fontSize=10,
                textColor=colors.HexColor('#7f8c8d'),
                alignment=TA_CENTER,
                spaceAfter=20
            )

            url = report_data.get('url', 'Unknown URL')
            timestamp = report_data.get('timestamp', datetime.now().isoformat())

            story.append(Paragraph(f'<b>URL:</b> {url}', meta_style))
            story.append(Paragraph(f'<b>Generated:</b> {timestamp}', meta_style))
            story.append(Spacer(1, 20))

            # Overall Score
            score = report_data.get('overall_score', 0)
            score_color = '#27ae60' if score >= 80 else '#f39c12' if score >= 60 else '#e74c3c'

            score_style = ParagraphStyle(
                'ScoreStyle',
                parent=styles['Heading1'],
                fontSize=48,
                textColor=colors.HexColor(score_color),
                alignment=TA_CENTER,
                spaceAfter=5,
                fontName='Helvetica-Bold'
            )
            story.append(Paragraph(f'{score}%', score_style))

            score_label_style = ParagraphStyle(
                'ScoreLabelStyle',
                parent=styles['Normal'],
                fontSize=14,
                textColor=colors.HexColor('#34495e'),
                alignment=TA_CENTER,
                spaceAfter=20
            )
            story.append(Paragraph('Overall Compliance Score', score_label_style))
            story.append(Spacer(1, 10))

            # Summary Stats
            total_issues = report_data.get('total_issues', 0)
            high = report_data.get('high_priority', 0)
            medium = report_data.get('medium_priority', 0)
            low = report_data.get('low_priority', 0)

            stats_style = ParagraphStyle(
                'StatsStyle',
                parent=styles['Normal'],
                fontSize=12,
                textColor=colors.HexColor('#34495e'),
                alignment=TA_CENTER,
                spaceAfter=5
            )

            story.append(Paragraph(f'<b>Total Issues:</b> {total_issues}', stats_style))
            story.append(Paragraph(f'<b>High Priority:</b> {high} &nbsp;|&nbsp; <b>Medium Priority:</b> {medium} &nbsp;|&nbsp; <b>Low Priority:</b> {low}', stats_style))
            story.append(Spacer(1, 30))

            # Category Scores
            story.append(Paragraph('Category Scores', styles['Heading2']))
            story.append(Spacer(1, 10))

            category_data = []
            category_data.append(['Category', 'Score', 'Status'])

            categories = report_data.get('categories', {})
            for cat_name, cat_data in categories.items():
                if isinstance(cat_data, dict):
                    score_cat = cat_data.get('score', 0)
                    status = '✅ Compliant' if score_cat >= 80 else '⚠️ Partially Compliant' if score_cat >= 60 else '❌ Non-Compliant'
                    category_data.append([
                        cat_name.title(),
                        f'{score_cat}%',
                        status
                    ])

            if len(category_data) > 1:
                table = Table(category_data, colWidths=[2.5*inch, 1.5*inch, 2.5*inch])
                table.setStyle(TableStyle([
                    ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#3498db')),
                    ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                    ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                    ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                    ('FONTSIZE', (0, 0), (-1, 0), 12),
                    ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                    ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
                    ('GRID', (0, 0), (-1, -1), 1, colors.black),
                    ('FONTSIZE', (0, 1), (-1, -1), 10),
                    ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                ]))
                story.append(table)

            story.append(Spacer(1, 30))

            # Issues
            issues = report_data.get('issues', [])
            if issues:
                story.append(Paragraph('Issues Found', styles['Heading2']))
                story.append(Spacer(1, 10))

                issue_style = ParagraphStyle(
                    'IssueStyle',
                    parent=styles['Normal'],
                    fontSize=10,
                    textColor=colors.HexColor('#2c3e50'),
                    leftIndent=10,
                    spaceAfter=6
                )

                for issue in issues:
                    if isinstance(issue, dict):
                        severity = issue.get('severity', 'low')
                        icon = '🔴' if severity == 'high' else '🟡' if severity == 'medium' else '🟢'
                        message = issue.get('message', str(issue))
                        category = issue.get('category', 'General')
                        issue_text = f'{icon} <b>[{category.title()}]</b> {message}'
                        story.append(Paragraph(issue_text, issue_style))
                        story.append(Spacer(1, 3))

            # Recommendations
            recommendations = report_data.get('recommendations', [])
            if recommendations:
                story.append(Spacer(1, 30))
                story.append(Paragraph('Recommendations', styles['Heading2']))
                story.append(Spacer(1, 10))

                rec_style = ParagraphStyle(
                    'RecStyle',
                    parent=styles['Normal'],
                    fontSize=10,
                    textColor=colors.HexColor('#2c3e50'),
                    leftIndent=10,
                    spaceAfter=6
                )

                for rec in recommendations:
                    if isinstance(rec, dict):
                        priority = rec.get('priority', 'low')
                        icon = '🔴' if priority == 'high' else '🟡' if priority == 'medium' else '🟢'
                        message = rec.get('message', str(rec))
                        category = rec.get('category', 'General')
                        rec_text = f'{icon} <b>[{category.title()}]</b> {message}'
                        story.append(Paragraph(rec_text, rec_style))
                        story.append(Spacer(1, 3))

            # Build PDF
            doc.build(story)
            logger.info(f"PDF report generated: {filepath}")
            return filepath

        except Exception as e:
            logger.error(f"PDF generation error: {str(e)}")
            # Create simple text file as fallback
            try:
                txt_path = filepath.replace('.pdf', '.txt')
                with open(txt_path, 'w', encoding='utf-8') as f:
                    f.write("=" * 60 + "\n")
                    f.write("ComplianceGuard AI Report\n")
                    f.write("=" * 60 + "\n\n")
                    f.write(f"URL: {report_data.get('url', '')}\n")
                    f.write(f"Score: {report_data.get('overall_score', 0)}%\n")
                    f.write(f"Total Issues: {report_data.get('total_issues', 0)}\n\n")

                    f.write("Category Scores:\n")
                    for cat_name, cat_data in report_data.get('categories', {}).items():
                        if isinstance(cat_data, dict):
                            f.write(f"  {cat_name.title()}: {cat_data.get('score', 0)}%\n")

                    f.write("\nIssues Found:\n")
                    for issue in report_data.get('issues', []):
                        if isinstance(issue, dict):
                            f.write(f"  - {issue.get('message', '')}\n")

                    f.write("\nRecommendations:\n")
                    for rec in report_data.get('recommendations', []):
                        if isinstance(rec, dict):
                            f.write(f"  - {rec.get('message', '')}\n")
                return txt_path
            except:
                raise
