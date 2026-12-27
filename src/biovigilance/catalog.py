"""Curated catalog of therapeutic antibodies (matching mAbSight) and GLP-1 agonists for PV signal monitoring."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List


@dataclass(frozen=True)
class MonitoredDrug:
    """Clinical and regulatory metadata for a monitored biologic or peptide drug."""

    key: str
    inn: str
    brand: str
    drug_class: str
    atc_code: str
    target: str
    originator: str
    expected_label_signals: List[str]
    clinical_pv_context: str


MONITORED_DRUGS: Dict[str, MonitoredDrug] = {
    "Trastuzumab (Herceptin)": MonitoredDrug(
        key="Trastuzumab (Herceptin)",
        inn="TRASTUZUMAB",
        brand="Herceptin®",
        drug_class="Monoclonal Antibody (IgG1)",
        atc_code="L01FD01",
        target="HER2 (ErbB2)",
        originator="Roche / Genentech",
        expected_label_signals=[
            "EJECTION FRACTION DECREASED",
            "CARDIAC FAILURE",
            "CARDIOTOXICITY",
            "INFUSION RELATED REACTION",
            "INTERSTITIAL LUNG DISEASE",
        ],
        clinical_pv_context=(
            "Black-box / SmPC warning for left ventricular dysfunction & cardiomyopathy (especially with anthracyclines) "
            "and infusion reactions. Links directly to mAbSight structural CQA analysis."
        ),
    ),
    "Pembrolizumab (Keytruda)": MonitoredDrug(
        key="Pembrolizumab (Keytruda)",
        inn="PEMBROLIZUMAB",
        brand="Keytruda®",
        drug_class="Monoclonal Antibody (IgG4)",
        atc_code="L01FF02",
        target="PD-1",
        originator="MSD (Merck)",
        expected_label_signals=[
            "PNEUMONITIS",
            "COLITIS",
            "HYPOTHYROIDISM",
            "HEPATITIS",
            "IMMUNE-MEDIATED LUNG DISEASE",
        ],
        clinical_pv_context=(
            "Immune checkpoint inhibitor with hallmark immune-related adverse events (irAEs): pneumonitis, colitis, "
            "endocrinopathies (thyroiditis/hypophysitis), and autoimmune hepatitis."
        ),
    ),
    "Adalimumab (Humira)": MonitoredDrug(
        key="Adalimumab (Humira)",
        inn="ADALIMUMAB",
        brand="Humira®",
        drug_class="Monoclonal Antibody (IgG1)",
        atc_code="L04AB04",
        target="TNF-α",
        originator="AbbVie",
        expected_label_signals=[
            "INJECTION SITE PAIN",
            "INJECTION SITE ERYTHEMA",
            "PNEUMONIA",
            "TUBERCULOSIS",
            "PSORIASIS",
        ],
        clinical_pv_context=(
            "Anti-TNF biologic with high-volume real-world reporting: injection-site reactions, serious/opportunistic "
            "infections (TB reactivation), and biosimilar switching / product-complaint noise in spontaneous reporting."
        ),
    ),
    "Bevacizumab (Avastin)": MonitoredDrug(
        key="Bevacizumab (Avastin)",
        inn="BEVACIZUMAB",
        brand="Avastin®",
        drug_class="Monoclonal Antibody (IgG1)",
        atc_code="L01FG01",
        target="VEGF-A",
        originator="Roche / Genentech",
        expected_label_signals=[
            "HYPERTENSION",
            "PROTEINURIA",
            "GASTROINTESTINAL PERFORATION",
            "PULMONARY EMBOLISM",
            "EPISTAXIS",
        ],
        clinical_pv_context=(
            "Anti-angiogenic mAb with mechanism-driven vascular toxicities: hypertension, proteinuria, hemorrhage, "
            "thromboembolism, and GI perforation."
        ),
    ),
    "Rituximab (MabThera)": MonitoredDrug(
        key="Rituximab (MabThera)",
        inn="RITUXIMAB",
        brand="MabThera® / Rituxan®",
        drug_class="Monoclonal Antibody (Chimeric IgG1)",
        atc_code="L01FA01",
        target="CD20",
        originator="Roche / Biogen",
        expected_label_signals=[
            "INFUSION RELATED REACTION",
            "NEUTROPENIA",
            "CYTOKINE RELEASE SYNDROME",
            "PROGRESSIVE MULTIFOCAL LEUKOENCEPHALOPATHY",
            "HEPATITIS B REACTIVATION",
        ],
        clinical_pv_context=(
            "B-cell depleting chimeric mAb monitored for infusion/cytokine-release reactions, severe infections, "
            "HBV reactivation, and rare PML signals."
        ),
    ),
    "Semaglutide (Ozempic / Wegovy)": MonitoredDrug(
        key="Semaglutide (Ozempic / Wegovy)",
        inn="SEMAGLUTIDE",
        brand="Ozempic® / Wegovy®",
        drug_class="GLP-1 Receptor Agonist (Peptide)",
        atc_code="A10BJ06",
        target="GLP-1R",
        originator="Novo Nordisk",
        expected_label_signals=[
            "NAUSEA",
            "VOMITING",
            "PANCREATITIS",
            "GASTROPARESIS",
            "INTESTINAL OBSTRUCTION",
            "OFF LABEL USE",
        ],
        clinical_pv_context=(
            "High-profile metabolic/weight-loss peptide subject to intense media notoriety bias, off-label/compounded "
            "use reports, GI dysmotility signals, and EU/US supply shortages."
        ),
    ),
    "Tirzepatide (Mounjaro / Zepbound)": MonitoredDrug(
        key="Tirzepatide (Mounjaro / Zepbound)",
        inn="TIRZEPATIDE",
        brand="Mounjaro® / Zepbound®",
        drug_class="Dual GIP / GLP-1 Agonist (Peptide)",
        atc_code="A10BX16",
        target="GIPR / GLP-1R",
        originator="Eli Lilly",
        expected_label_signals=[
            "NAUSEA",
            "INJECTION SITE PAIN",
            "DIARRHOEA",
            "VOMITING",
            "PANCREATITIS",
        ],
        clinical_pv_context=(
            "Next-generation incretin peptide exhibiting rapid post-marketing uptake (classic Weber effect in early "
            "FAERS reporting years) alongside GI and injection-site events."
        ),
    ),
}
