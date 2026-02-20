from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable
from reportlab.platypus import KeepTogether
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from datetime import date
import os


def generer_rapport(chantier, phases, depenses, ouvriers, output_path):

    doc = SimpleDocTemplate(
        output_path,
        pagesize=A4,
        rightMargin=2*cm,
        leftMargin=2*cm,
        topMargin=2*cm,
        bottomMargin=2*cm
    )

    styles = getSampleStyleSheet()

    # Styles personnalisés
    titre_style = ParagraphStyle('Titre', parent=styles['Title'],
                                  fontSize=22, textColor=colors.HexColor('#2c3e50'),
                                  spaceAfter=6, alignment=TA_CENTER)

    sous_titre_style = ParagraphStyle('SousTitre', parent=styles['Normal'],
                                       fontSize=11, textColor=colors.HexColor('#7f8c8d'),
                                       spaceAfter=4, alignment=TA_CENTER)

    section_style = ParagraphStyle('Section', parent=styles['Heading2'],
                                    fontSize=13, textColor=colors.white,
                                    backColor=colors.HexColor('#2c3e50'),
                                    spaceBefore=14, spaceAfter=8,
                                    leftIndent=-10, rightIndent=-10,
                                    borderPadding=(5, 10, 5, 10))

    label_style = ParagraphStyle('Label', parent=styles['Normal'],
                                  fontSize=10, textColor=colors.HexColor('#555555'))

    normal_style = ParagraphStyle('Normal2', parent=styles['Normal'],
                                   fontSize=10, textColor=colors.HexColor('#333333'))

    elements = []

    # ==================
    # EN-TÊTE
    # ==================
    elements.append(Spacer(1, 0.5*cm))
    elements.append(Paragraph("RAPPORT DE CHANTIER", titre_style))
    elements.append(Paragraph(chantier.nom, ParagraphStyle('NomChantier', parent=styles['Title'],
                                                             fontSize=18, textColor=colors.HexColor('#e67e22'),
                                                             alignment=TA_CENTER, spaceAfter=4)))
    elements.append(Paragraph(f"Généré le {date.today().strftime('%d/%m/%Y')}", sous_titre_style))
    elements.append(HRFlowable(width="100%", thickness=2, color=colors.HexColor('#e67e22'), spaceAfter=16))

    # ==================
    # INFOS GÉNÉRALES
    # ==================
    elements.append(Paragraph("📋  INFORMATIONS GÉNÉRALES", section_style))

    info_data = [
        ['Adresse', chantier.adresse],
        ['Budget total', f"{chantier.budget_total:,.0f} DH"],
        ['Total dépensé', f"{chantier.total_depenses():,.0f} DH"],
        ['Reste budget', f"{chantier.reste_budget():,.0f} DH"],
        ['Date de début', chantier.date_debut.strftime('%d/%m/%Y')],
        ['Date fin prévue', chantier.date_fin_prevue.strftime('%d/%m/%Y')],
        ['Statut', chantier.statut],
        ['Avancement global', f"{chantier.avancement_global()}%"],
    ]

    info_table = Table(info_data, colWidths=[5*cm, 12*cm])
    info_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (0, -1), colors.HexColor('#f2f3f4')),
        ('TEXTCOLOR', (0, 0), (0, -1), colors.HexColor('#2c3e50')),
        ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 10),
        ('ROWBACKGROUNDS', (0, 0), (-1, -1), [colors.white, colors.HexColor('#fafafa')]),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#dddddd')),
        ('PADDING', (0, 0), (-1, -1), 7),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
    ]))
    elements.append(info_table)
    elements.append(Spacer(1, 0.3*cm))

    # ==================
    # AVANCEMENT PHASES
    # ==================
    if phases:
        elements.append(Paragraph("🏗️  PHASES ET AVANCEMENT", section_style))

        phase_data = [['Phase', 'Tâches', 'Avancement']]
        for phase in phases:
            nb_taches = len(phase.taches)
            nb_terminees = sum(1 for t in phase.taches if t.statut == 'Terminée')
            phase_data.append([
                phase.nom,
                f"{nb_terminees}/{nb_taches} terminées",
                f"{phase.avancement}%"
            ])

        phase_table = Table(phase_data, colWidths=[9*cm, 5*cm, 3*cm])
        phase_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#e67e22')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#fef9f0')]),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#dddddd')),
            ('PADDING', (0, 0), (-1, -1), 7),
            ('ALIGN', (2, 0), (2, -1), 'CENTER'),
        ]))
        elements.append(phase_table)
        elements.append(Spacer(1, 0.3*cm))

    # ==================
    # DÉPENSES
    # ==================
    if depenses:
        elements.append(Paragraph("💸  DÉPENSES", section_style))

        # Par catégorie
        par_categorie = {}
        for d in depenses:
            par_categorie[d.categorie] = par_categorie.get(d.categorie, 0) + d.montant

        cat_data = [['Catégorie', 'Montant']]
        for cat, montant in par_categorie.items():
            cat_data.append([cat, f"{montant:,.0f} DH"])
        cat_data.append(['TOTAL', f"{chantier.total_depenses():,.0f} DH"])

        cat_table = Table(cat_data, colWidths=[12*cm, 5*cm])
        cat_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#8e44ad')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTNAME', (0, -1), (-1, -1), 'Helvetica-Bold'),
            ('BACKGROUND', (0, -1), (-1, -1), colors.HexColor('#f2f3f4')),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('ROWBACKGROUNDS', (0, 1), (-1, -2), [colors.white, colors.HexColor('#fdf5ff')]),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#dddddd')),
            ('PADDING', (0, 0), (-1, -1), 7),
            ('ALIGN', (1, 0), (1, -1), 'RIGHT'),
        ]))
        elements.append(cat_table)
        elements.append(Spacer(1, 0.3*cm))

        # Détail des 10 dernières dépenses
        elements.append(Paragraph("Détail des dépenses :", ParagraphStyle('SousSect',
                        parent=styles['Normal'], fontSize=11, fontName='Helvetica-Bold',
                        textColor=colors.HexColor('#2c3e50'), spaceBefore=8, spaceAfter=6)))

        dep_data = [['Date', 'Description', 'Catégorie', 'Montant']]
        for d in depenses[:20]:
            dep_data.append([
                d.date_depense.strftime('%d/%m/%Y'),
                d.description[:40],
                d.categorie,
                f"{d.montant:,.0f} DH"
            ])

        dep_table = Table(dep_data, colWidths=[3*cm, 8*cm, 4*cm, 3*cm])
        dep_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#8e44ad')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 9),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#fdf5ff')]),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#dddddd')),
            ('PADDING', (0, 0), (-1, -1), 6),
            ('ALIGN', (3, 0), (3, -1), 'RIGHT'),
        ]))
        elements.append(dep_table)
        elements.append(Spacer(1, 0.3*cm))

    # ==================
    # OUVRIERS
    # ==================
    if ouvriers:
        elements.append(Paragraph("👷  MAIN D'ŒUVRE", section_style))

        ouv_data = [['Nom', 'Métier', 'Jours travaillés', 'Salaire/jour', 'Total à payer']]
        total_global = 0
        for o in ouvriers:
            total_global += o.total_salaire()
            ouv_data.append([
                o.nom,
                o.metier,
                str(o.total_jours()),
                f"{o.salaire_journalier:,.0f} DH",
                f"{o.total_salaire():,.0f} DH"
            ])
        ouv_data.append(['', '', '', 'TOTAL', f"{total_global:,.0f} DH"])

        ouv_table = Table(ouv_data, colWidths=[4.5*cm, 3.5*cm, 3*cm, 3*cm, 3*cm])
        ouv_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#16a085')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTNAME', (3, -1), (-1, -1), 'Helvetica-Bold'),
            ('BACKGROUND', (0, -1), (-1, -1), colors.HexColor('#f2f3f4')),
            ('FONTSIZE', (0, 0), (-1, -1), 9),
            ('ROWBACKGROUNDS', (0, 1), (-1, -2), [colors.white, colors.HexColor('#e8f8f5')]),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#dddddd')),
            ('PADDING', (0, 0), (-1, -1), 6),
            ('ALIGN', (2, 0), (-1, -1), 'CENTER'),
        ]))
        elements.append(ouv_table)
        elements.append(Spacer(1, 0.3*cm))

    # ==================
    # PIED DE PAGE
    # ==================
    elements.append(Spacer(1, 1*cm))
    elements.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor('#cccccc')))
    elements.append(Paragraph(
        f"Rapport généré automatiquement — Suivi Chantier — {date.today().strftime('%d/%m/%Y')}",
        ParagraphStyle('Footer', parent=styles['Normal'], fontSize=8,
                       textColor=colors.HexColor('#aaaaaa'), alignment=TA_CENTER, spaceBefore=6)
    ))

    doc.build(elements)
    return output_path
