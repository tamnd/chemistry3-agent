"""The master catalogue of Chemistry 3.0: one line per volume.
Run: python3 tools/catalogue.py check | yaml | table | order | paths | graph | phases | coverage | volumes
Fields: code | title | level | year or grades | pages | chemistry prereqs | math3 prereqs | physics3 prereqs | CA sections
The checks read the Math 3.0 and Physics 3.0 catalogues from $MATH3_ROADMAP and $PHYSICS3_ROADMAP
(or from ~/github/tamnd/{math3,physics3}-handbook/roadmap.yaml).
"""
import sys
SHELVES = {
 "S": "School chemistry", "F": "Foundations and methods", "P": "Physical chemistry",
 "Q": "Quantum, theoretical and computational chemistry", "A": "Analytical chemistry and measurement",
 "I": "Inorganic chemistry", "O": "Organic chemistry", "B": "Biochemistry, chemical biology and medicinal chemistry",
 "M": "Polymers and materials", "E": "Environment, Earth, food and everyday life",
 "T": "Technology, catalysis, energy and industry", "X": "Frontiers",
}
DATA = """
S1|What Things Are Made Of|elementary|1,2|130||||
S2|Water, Ice and Steam|elementary|1,2|130||||
S3|Mixing and Separating|elementary|2,3|140|S1,S2|||
S4|Cooking, Rusting and Burning|elementary|3,4|150|S3|||
S5|Air, Rocks and Soil|elementary|3,4|150|S3|||
S6|The Kitchen Laboratory|elementary|4,5|170|S4|S6|S6|
S7|Particles and States of Matter|middle|6|220|S5,S6|S9||
S8|Elements, Compounds and Mixtures|middle|6,7|240|S7|||
S9|Chemical Reactions|middle|7,8|240|S8|S11||
S10|Acids, Bases and Salts|middle|8|220|S9|||
S11|Metals and Materials|middle|8|230|S9||S11|
S12|Chemistry of Life and the Environment|middle|8|240|S10|S13|S12|
S13|Atoms and the Periodic Table|high|9,10|300|S10,S11||S9|
S14|Bonding and Structure|high|10|300|S13|S16||
S15|Moles and Equations|high|10|300|S13|S15||
S16|Gases, Solutions and States of Matter|high|10,11|300|S14,S15|S17|S16|
S17|Energy and Rates of Reaction|high|10,11|320|S16|S18|S15|
S18|Chemical Equilibrium, Acids and Bases|high|11|320|S17|||
S19|Redox and Electrochemistry|high|11,12|300|S18||S19|
S20|The Elements and Their Compounds|high|11,12|340|S19|||
S21|Organic Chemistry at School|high|11,12|360|S18|||
S22|Polymers, Biomolecules and Materials|high|12|300|S12,S21|||
S23|The School Chemistry Laboratory|high|10,11,12|280|S15|S22|S23|
S24|Olympiad Chemistry: Physical and Inorganic|high|11,12|400|S20|S24||
S25|Olympiad Chemistry: Organic, Analytical and Biological|high|12|400|S22,S23,S24|||
F1|Mathematics for Chemists|undergraduate|1|360|S17|N1,A1||65
F2|Laboratory Practice and Safety|undergraduate|1|320|S23|||47
F3|Measurement and Statistics for Chemists|undergraduate|1|320|S23|P1|F2|79,80
F4|The Language of Chemistry: Names, Formulas and Structures|undergraduate|1|300|S21|||20,21,78
F5|Programming and Data for Chemists|undergraduate|2|380|F1,F3|C1||65
F6|History of Chemistry to 1945|undergraduate|2|400|S20,S21||F7|20
F7|Symmetry and Group Theory in Chemistry|undergraduate|3|380|F1,P1|A3||65,75
F8|Chemometrics and Experimental Design|graduate||400|F5,A3|C5||79,80
F9|Cheminformatics|graduate||420|F5,O2|D3||20,21
F10|Machine Learning for Chemistry|graduate||450|F5,Q1|C12|F12|65
F11|Philosophy of Chemistry|graduate||340|F6,Q1||F13|20
F12|History of Chemistry since 1945|graduate||420|F6,B1,Q1||F14|20
F13|Doing Research in Chemistry|graduate||320|F5,A3|||20
F14|How People Learn Chemistry|graduate||350|F3,P2||F16|20
F15|Chemical Safety, Hazards and Security|graduate||380|F2,O2,P4|||4,47,50,59
F16|Research in Chemistry Education|research||340|F13,F14|P2|F17|20
P1|General Chemistry: The Structure of Matter|undergraduate|1|460|S18|||65,78
P2|General Chemistry: Reactions and Energy|undergraduate|1|460|P1|N1||65,68,69
P3|Chemical Thermodynamics|undergraduate|2|460|P2,F1|N2|T1|68,69
P4|Chemical Kinetics|undergraduate|2|400|P2,F1|N4||67
P5|Molecular Spectroscopy|undergraduate|3|440|Q1,F7||E3|73
P6|Statistical Thermodynamics|undergraduate|3|420|P3,Q1|P1|T2|69
P7|Electrochemistry|undergraduate|3|420|P3,P4||E1|72
P8|Surface and Colloid Chemistry|undergraduate|4|400|P7|||66
P9|Photochemistry|undergraduate|4|400|P4,P5|||74
P10|Nuclear and Radiochemistry|undergraduate|4|400|P4,A1||H1|70,8
P11|Solutions, Electrolytes and Ionic Liquids|graduate||420|P6,P7||T3|68
P12|Electrode Kinetics and Electrochemical Methods|graduate||450|P7|N9||72
P13|Surface Science|graduate||420|P5,P8||C1|66
P14|Chemical Reaction Dynamics|graduate||440|P5,P6||Q4|67
P15|Magnetic Resonance|graduate||480|P5,A2|N8|Q3|77,73
P16|Laser and Ultrafast Spectroscopy|graduate||440|P5||E7|73
P17|Reaction Networks and Stochastic Chemistry|graduate||440|P6|N10,P4|T5|67
P18|Phase Equilibria, Calorimetry and Applied Thermodynamics|graduate||440|P6|C4||68,69
P19|Photophysics and Radiation Chemistry|graduate||400|P9,P10|||74,8
P20|Electron Transfer and Proton-Coupled Electron Transfer|research||380|P12,Q6|||72,74
P21|Polariton Chemistry|research||360|P16,Q8||Q6|73,74
P22|Cold and Controlled Chemistry|research||380|P14,Q3||Q8|67
P23|Water, Ice and Aqueous Interfaces|research||380|P11,P13,Q5|||66,68,69
P24|Watching Reactions as They Happen|research||380|P14,P16||E13|73,67
P25|The Electrochemical Interface|research||400|P12,P13,Q5|||72,66
P26|Frontiers of Magnetic Resonance|research||380|P15||Q12|77
Q1|Quantum Chemistry|undergraduate|3|500|P2,F1|A2,N4|Q1|65
Q2|Computational Chemistry|undergraduate|4|440|P6,F5|||65
Q3|Electronic Structure Theory|graduate||520|Q2,F7|C3|Q3|65
Q4|Density Functional Theory|graduate||460|Q3|N17|C1|65,76
Q5|Molecular Simulation|graduate||480|Q2|C13||65,69
Q6|Theory of Reaction Rates and Nonadiabatic Dynamics|graduate||440|P4,Q3,Q5|P6||67
Q7|Intermolecular Forces|graduate||380|Q2|||65,66
Q8|Excited States and Theoretical Spectroscopy|graduate||420|P5,Q4|||73,74
Q9|Strong Electron Correlation in Molecules|research||400|Q4||C14|65
Q10|Machine-Learned Potentials and Foundation Models|research||420|Q4,Q5,F10|||65,69
Q11|Quantum Computing for Chemistry|research||400|Q3||Q5|65
Q12|Free Energy, Rare Events and Enhanced Sampling|research||380|Q6|||69,67
Q13|Relativistic Quantum Chemistry|research||380|Q4||R1|65,70
Q14|Accurate Thermochemistry and New Functionals|research||380|Q4|||69,65
Q15|Multiscale Modelling and Enzyme Simulation|research||400|Q4,Q5,B1|||65,7
Q16|Nuclear Quantum Effects|research||360|Q6|||67,65
A1|Quantitative Analysis|undergraduate|2|440|P2,F2,F3|||79
A2|Structure Determination by Spectroscopy|undergraduate|2|440|O1|||73,80
A3|Instrumental Analysis|undergraduate|3|460|A1,A2||E1|79,80,73
A4|Separation Science|graduate||440|A3,P3|N9||80,66,64
A5|Mass Spectrometry|graduate||440|A3|||73,80,9
A6|X-ray Crystallography and Diffraction|graduate||480|A3,F7|N8|E3|75
A7|Electroanalysis and Chemical Sensors|graduate||420|A3,P7|||72,79,80
A8|Electron Microscopy and Surface Analysis|graduate||440|A3||C1|73,66
A9|Vibrational and Optical Spectroscopy|graduate||440|A3,P5||E6|73,79
A10|Forensic and Trace Analysis|graduate||400|A4,A5|||4,80
A11|Elemental Analysis and Chemical Metrology|graduate||400|A3|P2|Q4|79
A12|Proteomics, Metabolomics and Lipidomics|research||420|A4,A5,B2,F8|||9,13,64
A13|Single-Cell and Single-Molecule Analysis|research||380|A9,B3|||9,3
A14|Cryo-EM and Electron Diffraction|research||420|A6,A8,B1|||75,9
A15|Lab on a Chip, Wearables and Diagnostics|research||380|A7,B1|||9,80
A16|Chemical Imaging|research||380|A5,A9|||73,9
A17|Nontarget Analysis and the Exposome|research||380|A10|||4,80,59
A18|Chemistry at Synchrotrons and X-ray Lasers|research||400|A6,A8||E5|73,75,79
I1|Main Group Chemistry|undergraduate|2|440|P2|||78
I2|Coordination Chemistry|undergraduate|3|440|I1,F7|||78
I3|Organometallic Chemistry|undergraduate|4|440|I2,O2|||29
I4|Bioinorganic Chemistry|graduate||450|I2,B1|||78,6
I5|Advanced Main Group Chemistry|graduate||440|I1,Q1|||78,29
I6|Ligand Field Theory and Electronic Structure|graduate||420|I2,P5|A8||73,77,78
I7|Inorganic Reaction Mechanisms|graduate||400|I3,P4|||67
I8|Lanthanides and Actinides|graduate||400|I2,Q1|||78,70
I9|Clusters and Molecular Magnetism|graduate||400|I6||C6|77,78
I10|Low-Valent Main Group Chemistry and Small Molecules|research||400|I3,I5|||29,78
I11|Nitrogen Fixation and Multielectron Chemistry|research||420|I4,I7|||67,78,6
I12|The Chemistry of Superheavy Elements|research||360|I8,P10||H18|70,78
I13|Photoactive Complexes of Earth-Abundant Metals|research||380|I6,P9|||74,78
I14|Single-Molecule Magnets and Molecular Qubits|research||400|I8,I9,P15|||77
I15|High-Pressure Chemistry|research||380|I5,M2||C7|78,69,75
O1|Organic Chemistry I|undergraduate|1|500|F4,P1|||21,23
O2|Organic Chemistry II|undergraduate|2|500|O1,P2|||21,25
O3|Physical Organic Chemistry|undergraduate|3|440|O2,P4|||22
O4|Organic Synthesis|undergraduate|4|480|O3,A2|||21,23,24
O5|Heterocyclic Chemistry|undergraduate|4|420|O3|||27,28
O6|Stereochemistry and Conformation|graduate||400|O4|||22,24
O7|Reactive Intermediates and Pericyclic Reactions|graduate||440|O3,Q1|||22,24
O8|Transition-Metal Catalysis in Organic Synthesis|graduate||460|I3,O4|||29,25,21
O9|Asymmetric Synthesis|graduate||440|O6,O8|||21,23
O10|Natural Products and Biosynthesis|graduate||480|O4,O5,B2|||30,31,32,26
O11|Carbohydrate Chemistry|graduate||420|O4,B1|||33
O12|Supramolecular Chemistry|graduate||420|O3,P3|||22,28
O13|Organic Chemistry of Fluorine, Sulfur, Phosphorus, Boron and Silicon|graduate||440|O4,I1|||29,23
O14|Heterocycles in Modern Synthesis|graduate||420|O5,O8|||27,28
O15|Total Synthesis|research||440|O9,O10|||30,31,32,24
O16|C-H Functionalization|research||420|O8|||29,25,21
O17|Skeletal Editing and Late-Stage Functionalization|research||400|O14|||27,28
O18|Photoredox Catalysis and Electrosynthesis|research||420|O8,P9,P7|||74,72,21,23
O19|Organocatalysis|research||380|O9|||21,22
O20|Molecular Machines|research||400|O12,P9|||22
O21|Glycans and Automated Assembly|research||380|O11|||33,26
B1|Biochemistry|undergraduate|2|500|O1,P2|||6
B2|Metabolism and Bioenergetics|undergraduate|3|440|B1,P3|||13,7
B3|Molecular Biology for Chemists|undergraduate|3|420|B1|||3,9
B4|Chemical Biology|undergraduate|4|440|B3,O2|||6,9,26
B5|Medicinal Chemistry|undergraduate|4|460|B2,O3|||1,63
B6|Enzymes: Mechanism and Kinetics|graduate||460|B2,O3|||7
B7|Structural Biochemistry|graduate||440|B3,P3||B8|6,9
B8|Nucleic Acid Chemistry|graduate||420|B4|||33,26,3
B9|Peptide and Protein Chemistry|graduate||440|B4|||34
B10|Lipids and Membranes|graduate||400|B2|||6,13
B11|Pharmacology and Toxicology|graduate||460|B5|N4||1,4
B12|Pharmaceutical Chemistry and Drug Delivery|graduate||440|B5,P8|||63,64
B13|Immunochemistry, Hormones and Signalling|graduate||440|B2,B3|||2,15,14
B14|Plant and Microbial Biochemistry|graduate||440|B2,B3|||10,11,5
B15|Comparative and Nutritional Biochemistry|graduate||400|B2|||12,13,18
B16|Drug Discovery and New Modalities|research||440|B11|||1,63
B17|Protein Design from First Principles|research||440|B7,B9,F10|||34,6
B18|Enzyme Engineering and Biocatalysis|research||420|B6,O9|||7,16
B19|Bioorthogonal and In-Cell Chemistry|research||400|B8,B9|||9,26
B20|RNA Therapeutics and Gene Editing Chemistry|research||420|B8,B12|||3,63
B21|Synthetic Biology and Engineered Metabolism|research||420|B14|||10,11,16
B22|Induced Proximity and Targeted Degradation|research||400|B9,B11|||1,6
B23|Condensates, Aggregates and Amyloid|research||400|B7||C4|14,6
B24|Radiopharmaceuticals and Molecular Imaging|research||400|B11,I8,P10|||8,63
B25|Antimicrobials, Resistance and Vaccines|research||420|B11,B13,B14|||1,10,15
B26|Peptide Hormones, Metabolism and Obesity Medicines|research||400|B9,B11,B13|||2,13,14
B27|The Chemistry of Venoms, Oceans and Unusual Life|research||380|B14,B15,O10|||12,26,4
M1|Polymer Chemistry|undergraduate|3|440|O2,P3,P4|||35
M2|Solid State Chemistry|undergraduate|4|440|I2,P3|A3||75,78
M3|Materials Chemistry|undergraduate|4|460|M1,M2|||76,57,66
M4|Physical Chemistry of Polymers|graduate||460|M1,P6||C4|35,36
M5|Nanochemistry|graduate||440|M3,P8|||66,76
M6|Soft Matter, Liquid Crystals and Self-Assembly|graduate||420|M1,P8|||75,66
M7|Ceramics, Glass and Cement|graduate||440|M3|||57,58
M8|Metals, Alloys and Corrosion|graduate||440|M3,P7|||55,56,72
M9|Organic Electronics, Dyes and Pigments|graduate||420|M3,P19|||41,76
M10|Porous Materials|graduate||420|M3,P8|||66,78
M11|Semiconductor and Thin-Film Chemistry|graduate||420|M3,P8||C5|76,75
M12|Biomaterials|graduate||400|M3,B1|||63,38
M13|Battery Materials|research||440|T15,P12|||52,72
M14|Perovskites and Photovoltaic Materials|research||420|M9,M11|||52,76
M15|Reticular Chemistry: MOFs and COFs|research||440|M10,A6|||66,75,78
M16|Two-Dimensional Materials and MXenes|research||400|M5|||76,66,57
M17|Quantum Dots and Nanocrystals|research||400|M5,P9|||76,73
M18|Recyclable and Sequence-Defined Polymers|research||420|M4,B9|||35,36,38
M19|Adaptive, Responsive and Living Materials|research||400|M4,M6,M12|||36,39,40
M20|Quantum Materials from the Chemist's Side|research||420|M3,Q4||C2|76,77,75
M21|Nonequilibrium Self-Assembly|research||380|M6,O12,P17|||66,36
M22|Carbon Nanostructures and On-Surface Synthesis|research||400|M5,O7,P13|||25,66
M23|High-Entropy and Metastable Materials|research||400|M8,P18|||55,56,57
M24|Low-Carbon Cement, Glass and Ceramics|research||380|M7|||57,58
E1|Chemistry of Everyday Things|undergraduate|1|320|S20,S22|||62,46
E2|Environmental Chemistry|undergraduate|2|440|P2|||59,61
E3|Food Chemistry|undergraduate|3|420|B1|||17
E4|Geochemistry|undergraduate|4|420|I1,P3|||53
E5|Atmospheric Chemistry|graduate||440|E2,P4||B6|59,53
E6|Aquatic Chemistry and Water Treatment|graduate||440|E2,P3,P4|||61,60
E7|Soil and Agricultural Chemistry|graduate||420|E2,E4,B1|||19,5
E8|Marine Chemistry|graduate||400|E4,E6|||61,53
E9|Cosmochemistry and Astrochemistry|graduate||440|E4,P5||A2|53,73
E10|Isotope Geochemistry|graduate||420|E4,P10|||53,70
E11|Fragrance, Flavour and Cosmetics|graduate||400|E3,O4|||62,17
E12|Chemistry of Art and Archaeology|graduate||400|A3,I1|||20,53,42
E13|Aerosols, Clouds and Climate|research||400|E5||B6,B11|59
E14|PFAS and the Forever Chemicals Problem|research||380|E6,O13|||59,61,60,4
E15|Microplastics and Emerging Contaminants|research||380|E6,M1|||61,4,59
E16|The Carbon Cycle and Carbon Removal|research||420|E8,E10||B11|53,61
E17|Interstellar Chemistry|research||400|E9||A5|73,53
E18|Planets, Exoplanets and the Deep Earth|research||400|E9,E10||A9,A17|53
E19|Future Food Systems|research||400|E3,E7,B15|||17,18,19,5
E20|Smell, Taste and the Chemical Senses|research||380|E11,B7,F10|||62,17
T1|Chemical Engineering Principles|undergraduate|2|420|P2,F1|||48
T2|Transport Phenomena and Unit Operations|undergraduate|3|460|T1,P3|N4||48,47
T3|Green Chemistry|undergraduate|3|380|O2,P3,E2|||60,21
T4|Industrial Chemistry|undergraduate|3|440|T1,I1,O2|||45,49
T5|Catalysis|undergraduate|4|420|I2,O3|||67
T6|Chemical Reaction Engineering|undergraduate|4|420|T2,P4|C1||48,67
T7|Heterogeneous Catalysis|graduate||460|T5,P8|||67,66
T8|Process Design, Control and Safety|graduate||460|T4,T6|C24||48,47
T9|Fuels, Refining and Combustion|graduate||440|T4,T6|||51
T10|Extractive Metallurgy|graduate||420|T4,P7|||54,55,56
T11|Polymer Processing: Plastics, Rubber and Fibres|graduate||440|T2,M1||M5|37,38,39,40
T12|Coatings, Surfactants and Formulation|graduate||420|P8,M1|||42,46,45
T13|Bioprocess Engineering|graduate||420|T6,B2,B3|||16
T14|Cellulose, Lignin and Industrial Carbohydrates|graduate||420|T4,M1,B1|||43,44
T15|Electrochemical Energy Conversion and Storage|graduate||440|M3,P7|||52
T16|Nuclear Chemical Technology|graduate||400|P10,T4||B9|71,70
T17|Waste Treatment and Recycling|graduate||400|T4,E2,T2|||60,37
T18|Fine Chemicals, Process Chemistry and Scale-Up|graduate||440|T6,O4|||45,48,63,47,49
T19|Electrocatalysis|research||420|P12,T7|||72,67,52
T20|Green Ammonia and Low-Carbon Fertilizer|research||400|T7,T8|||49,19,67
T21|Carbon Dioxide Capture and Use|research||420|T7,T8|||49,60,45
T22|Solar Fuels and Artificial Photosynthesis|research||420|T7,P9,T15|||52,74
T23|Flow Chemistry and Continuous Manufacturing|research||400|T8,T18|||48,47,64,45
T24|Plastics Upcycling and the Circular Economy|research||400|T7,T11,T17|||37,38,39,60
T25|Single-Atom and Computational Catalyst Design|research||420|T7,Q4|||67,66
T26|Critical Minerals and Battery Recycling|research||420|T10,T15,I8|||54,55,56
T27|The Chemistry of Chip Making|research||420|M11,P9,T12|||74,76,41
T28|Biorefineries and Materials from Wood|research||400|T13,T14|||43,44,40,16
T29|Sustainable Coatings, Detergents and Adhesives|research||380|T12|||42,46
T30|Electrofuels, Hydrogen and Clean Combustion|research||400|T9,T15|||51,52
T31|New Nuclear Fuel Cycles and Fusion Chemistry|research||380|T16,I8|N4||71,70
X1|The Origins of Life|research||440|B8,E9,P17|||6,20,53,26
X2|Autonomous Laboratories|research||400|F8,F10,T18|||47,65,79
X3|Artificial Intelligence for Molecular Discovery|research||420|F9,F10,O4|||21,65,1
X4|Systems Chemistry and Chemical Computing|research||400|O12,P17|||22,67
X5|Chirality and the Origin of Handedness|research||420|O9,P17|||22,73,21
X6|Chemistry under Extreme Conditions|research||380|I15,Q4|||69,78
X7|A Carbon-Neutral Chemical Industry|research||420|T20,T21,T30|||45,49,51,48
X8|Open, Reproducible and Fair Chemistry|research||360|F9,F13|||20
X9|Open Problems of Chemistry in 2026|research||420|I11,O17,P20,Q10,X1|||20,65
"""
FILES = {"S":"S-school.md","F":"F-foundations.md","P":"P-physical.md","Q":"Q-quantum-computational.md",
 "A":"A-analytical.md","I":"I-inorganic.md","O":"O-organic.md","B":"B-biochemistry.md",
 "M":"M-materials.md","E":"E-environment-food.md","T":"T-technology.md","X":"X-frontiers.md"}
def anchor(v):
    import re
    h=(v["code"]+" "+v["title"]).lower()
    return re.sub(r"[^\w -]","",h).replace(" ","-")  # GitHub keeps letters such as é
def link(v): return f"[{v['code']}]({FILES[v['code'][0]]}#{anchor(v)})"
LEVELS = ["elementary","middle","high","undergraduate","graduate","research"]
def other_levels(env, repo):
    """Levels of the volumes of a sister project from its roadmap.yaml, if a checkout is found."""
    import os,re
    p=os.environ.get(env,os.path.expanduser(f"~/github/tamnd/{repo}-handbook/roadmap.yaml"))
    if not os.path.exists(p): return None
    out={}
    for b in re.split(r"\n  - code: ",open(p).read())[1:]:
        m=re.search(r"\n    level: (\S+)",b)
        if m: out[b.split("\n")[0].strip()]=m.group(1)
    return out
def load():
    vols = []
    for line in DATA.strip().splitlines():
        c,t,l,y,p,pre,m,ph,cas = line.split("|")
        sp=lambda x:[k for k in x.split(",") if k]
        v = dict(code=c,title=t,level=l,pages=int(p),prereqs=sp(pre),
                 math3=["math3:"+x for x in sp(m)],phys3=["physics3:"+x for x in sp(ph)],cas=sorted(int(x) for x in sp(cas)))
        if l in ("elementary","middle","high"): v["grades"]=[int(x) for x in y.split(",")]
        elif l=="undergraduate": v["year"]=int(y)
        vols.append(v)
    return vols
def q(t): return '"'+t+'"' if ':' in t else t   # YAML needs quotes around a title with a colon
def slug(t):
    import re
    import unicodedata
    s=unicodedata.normalize("NFKD",t).encode("ascii","ignore").decode().lower().replace("'","")
    return re.sub(r"[^a-z0-9]+","-",s).strip("-")
def rank(v): return (LEVELS.index(v["level"]), v.get("year",0) if v["level"]=="undergraduate" else 0)
def check(vols):
    by={v["code"]:v for v in vols}; errs=[]
    if len(by)!=len(vols): errs.append("duplicate code")
    for v in vols:
        for p in v["prereqs"]:
            if p not in by: errs.append(f"{v['code']}: unknown {p}"); continue
            q=by[p]
            if LEVELS.index(q["level"])>LEVELS.index(v["level"]): errs.append(f"{v['code']}: {p} higher level")
            if q["level"]==v["level"]=="undergraduate" and q["year"]>v["year"]: errs.append(f"{v['code']}: {p} later year")
    # cycles and closure
    clo={}
    def closure(c,stack=()):
        if c in stack: errs.append("cycle "+"->".join(stack+(c,))); return set()
        if c in clo: return clo[c]
        s=set()
        for p in by[c]["prereqs"]:
            if p in by: s|={p}|closure(p,stack+(c,))
        clo[c]=s; return s
    for v in vols: closure(v["code"])
    for v in vols:
        for p in v["prereqs"]:
            others=[o for o in v["prereqs"] if o!=p and o in by]
            if any(p in clo[o] for o in others): errs.append(f"{v['code']}: {p} redundant")
    for key,env,repo,name in (("math3","MATH3_ROADMAP","math3","Math 3.0"),("phys3","PHYSICS3_ROADMAP","physics3","Physics 3.0")):
        lv=other_levels(env,repo)
        if lv is None: print(f"warning: no {name} catalogue found, its codes are not checked",file=sys.stderr); continue
        for v in vols:
            for m in v[key]:
                k=m.split(":")[1]
                if k not in lv: errs.append(f"{v['code']}: {m} not in {name}")
                elif LEVELS.index(lv[k])>LEVELS.index(v["level"]): errs.append(f"{v['code']}: {m} higher level")
    # pages inside the range of the level, consecutive codes, unique titles, and the CA sections
    for l,(a,b) in PAGES.items():
        errs+=[f"{v['code']}: {v['pages']} pages outside {a} to {b}" for v in vols if v["level"]==l and not a<=v["pages"]<=b]
    for sh in SHELVES:
        ns=[int(v["code"][1:]) for v in vols if v["code"][0]==sh]
        if ns!=list(range(1,len(ns)+1)): errs.append(f"{sh}: codes not consecutive or not in order")
    ts=[v["title"] for v in vols]; errs+=[f"title twice: {t}" for t in set(ts) if ts.count(t)>1]
    for v in vols:
        if v["level"] in ("undergraduate","graduate","research") and not v["cas"]: errs.append(f"{v['code']}: no CA section")
        errs+=[f"{v['code']}: CA section {n} unknown" for n in v["cas"] if n not in CAS]
    for n in CAS:
        for l in ("graduate","research"):
            if not any(n in v["cas"] and v["level"]==l for v in vols) and (n,l) not in EXCEPTIONS: errs.append(f"CA {n} {CAS[n]}: no {l} volume")
            if any(n in v["cas"] and v["level"]==l for v in vols) and (n,l) in EXCEPTIONS: errs.append(f"CA {n}: {l} exception not needed")
    return errs, clo

PAGES = {"elementary":(120,200),"middle":(200,280),"high":(250,400),"undergraduate":(300,500),"graduate":(320,550),"research":(300,500)}
# The 80 sections of Chemical Abstracts, https://www.cas.org/training/documentation/references/ca-sections
CAS_NAMES = [
 "Pharmacology",
 "Mammalian Hormones",
 "Biochemical Genetics",
 "Toxicology",
 "Agrochemical Bioregulators",
 "General Biochemistry",
 "Enzymes",
 "Radiation Biochemistry",
 "Biochemical Methods",
 "Microbial, Algal, and Fungal Biochemistry",
 "Plant Biochemistry",
 "Nonmammalian Biochemistry",
 "Mammalian Biochemistry",
 "Mammalian Pathological Biochemistry",
 "Immunochemistry",
 "Fermentation and Bioindustrial Biochemistry",
 "Food and Feed Chemistry",
 "Animal Nutrition",
 "Fertilizers, Soils, and Plant Nutrition",
 "History, Education, and Documentation",
 "General Organic Chemistry",
 "Physical Organic Chemistry",
 "Aliphatic Compounds",
 "Alicyclic Compounds",
 "Benzene, Its Derivatives, and Condensed Benzenoid Compounds",
 "Biomolecules and Their Synthetic Analogs",
 "Heterocyclic Compounds (One Hetero Atom)",
 "Heterocyclic Compounds (More Than One Hetero Atom)",
 "Organometallic and Organometalloidal Compounds",
 "Terpenes and Terpenoids",
 "Alkaloids",
 "Steroids",
 "Carbohydrates",
 "Amino Acids, Peptides, and Proteins",
 "Chemistry of Synthetic High Polymers",
 "Physical Properties of Synthetic High Polymers",
 "Plastics Manufacture and Processing",
 "Plastics Fabrication and Uses",
 "Synthetic Elastomers and Natural Rubber",
 "Textiles and Fibers",
 "Dyes, Organic Pigments, Fluorescent Brighteners, and Photographic Sensitizers",
 "Coatings, Inks, and Related Products",
 "Cellulose, Lignin, Paper, and Other Wood Products",
 "Industrial Carbohydrates",
 "Industrial Organic Chemicals, Leather, Fats, and Waxes",
 "Surface-Active Agents and Detergents",
 "Apparatus and Plant Equipment",
 "Unit Operations and Processes",
 "Industrial Inorganic Chemicals",
 "Propellants and Explosives",
 "Fossil Fuels, Derivatives, and Related Products",
 "Electrochemical, Radiational, and Thermal Energy Technology",
 "Mineralogical and Geological Chemistry",
 "Extractive Metallurgy",
 "Ferrous Metals and Alloys",
 "Nonferrous Metals and Alloys",
 "Ceramics",
 "Cement, Concrete, and Related Building Materials",
 "Air Pollution and Industrial Hygiene",
 "Waste Treatment and Disposal",
 "Water",
 "Essential Oils and Cosmetics",
 "Pharmaceuticals",
 "Pharmaceutical Analysis",
 "General Physical Chemistry",
 "Surface Chemistry and Colloids",
 "Catalysis, Reaction Kinetics, and Inorganic Reaction Mechanisms",
 "Phase Equilibriums, Chemical Equilibriums, and Solutions",
 "Thermodynamics, Thermochemistry, and Thermal Properties",
 "Nuclear Phenomena",
 "Nuclear Technology",
 "Electrochemistry",
 "Optical, Electron, and Mass Spectroscopy and Other Related Properties",
 "Radiation Chemistry, Photochemistry, and Photographic and Other Reprographic Processes",
 "Crystallography and Liquid Crystals",
 "Electric Phenomena",
 "Magnetic Phenomena",
 "Inorganic Chemicals and Reactions",
 "Inorganic Analytical Chemistry",
 "Organic Analytical Chemistry",
]
CAS = dict(enumerate(CAS_NAMES,1))
CAS_GROUPS = {"Biochemistry":(1,20),"Organic":(21,34),"Macromolecular":(35,46),"Applied":(47,64),"Physical, inorganic and analytical":(65,80)}
# (section, level) pairs with no volume, each with its reason; coverage.md prints them
EXCEPTIONS = {
 (50,"research"): "Hazard policy (52-hazard-policy.md): explosives are taught as safety, history and treaties in F15, never as a research subject.",
}
def order(vols):
    """Reading order: a topological order; ties go to the lower level and year, then to catalogue order."""
    by={v["code"]:v for v in vols}; idx={v["code"]:i for i,v in enumerate(vols)}
    done=[]; seen=set()
    left=sorted(vols,key=lambda v:(rank(v),idx[v["code"]]))
    while left:
        for v in left:
            if all(p in seen for p in v["prereqs"]):
                done.append(v["code"]); seen.add(v["code"]); left.remove(v); break
        else: break   # a cycle or an unknown prerequisite, which check reports
    return done
def dependents(vols,clo):
    d={v["code"]:0 for v in vols}
    for c,s in clo.items():
        for p in s: d[p]+=1
    return d
PATHS = [
 ("School chemistry, from the kitchen to the last school year", ["S20","S22","S23"]),
 ("Olympiad student", ["S25"]),
 ("Curious adult with school chemistry", ["E1","F4","F6","P2"]),
 ("Chemistry degree: the undergraduate core", ["P5","P6","P7","Q2","A3","I3","O4","B2","F2"]),
 ("Physical chemist", ["P11","P13","P14","P16","P17","P18","P22","P23","P24"]),
 ("Theoretical and computational chemist", ["Q9","Q10","Q12","Q13","Q14","Q15","Q16","Q11","Q7"]),
 ("Analytical chemist", ["A12","A13","A15","A16","A17","A11","F8"]),
 ("Crystallographer and structural chemist", ["A14","A18","M15"]),
 ("NMR and EPR spectroscopist", ["P26","I14"]),
 ("Inorganic and organometallic chemist", ["I10","I11","I13","I14"]),
 ("Nuclear and f-element chemist", ["I12","T16","T31","B24","P19"]),
 ("Synthetic organic chemist", ["O15","O16","O17","O18","O19","O7","O13"]),
 ("Supramolecular and systems chemist", ["O20","X4","M21"]),
 ("Medicinal chemist", ["B16","B22","B25","B26","B12","X3"]),
 ("Chemical biologist", ["B19","B20","B17","B23","B6"]),
 ("Biotechnologist", ["B18","B21","T13"]),
 ("Polymer chemist", ["M18","M19","T11","T24"]),
 ("Materials chemist", ["M14","M15","M16","M17","M20","M22","M23"]),
 ("Battery and electrochemistry specialist", ["M13","P25","P20","T19","T26"]),
 ("Catalysis scientist", ["T19","T25","T20","T21","T22"]),
 ("Chemical engineer", ["T8","T9","T10","T17","T23","X7"]),
 ("Environmental and climate chemist", ["E13","E14","E15","E16"]),
 ("Geochemist and space chemist", ["E17","E18","E8","X1"]),
 ("Food, scent and formulation chemist", ["E19","E20","T29","T28"]),
 ("Data and automation chemist", ["F9","X2","X3","X8"]),
 ("Conservation and forensic scientist", ["E12","A10"]),
 ("Chemistry teacher and education researcher", ["S20","S22","S23","F16"]),
]
def path(goals,vols,clo,ordr):
    need=set(goals)
    for g in goals: need|=clo[g]
    uni=all(not g.startswith("S") for g in goals)   # university paths assume the school path
    return [c for c in ordr if c in need and not (uni and c.startswith("S"))]
if __name__=="__main__":
    vols=load(); cmd=sys.argv[1] if len(sys.argv)>1 else "check"
    errs,clo=check(vols)
    if cmd=="check":
        print("\n".join(errs) or "ok"); print(len(vols),"volumes",sum(v["pages"] for v in vols),"pages")
        from collections import Counter
        print(Counter(v["level"] for v in vols)); print(Counter(v["code"][0] for v in vols))
        sys.exit(1 if errs else 0)
    elif cmd=="yaml":   # yaml [SHELF]
        for v in vols:
            if len(sys.argv)>2 and v["code"][0]!=sys.argv[2]: continue
            print(f"### {v['code']} {v['title']}\n\n```yaml\ncode: {v['code']}\ntitle: {q(v['title'])}\nslug: {slug(v['title'])}\nshelf: {v['code'][0]}\nlevel: {v['level']}")
            if "year" in v: print(f"year: {v['year']}")
            if "grades" in v: print(f"grades: {v['grades']}")
            print(f"prereqs: [{', '.join(v['prereqs'])}]\nmath3: [{', '.join(v['math3'])}]\nphys3: [{', '.join(v['phys3'])}]\ncas: {v['cas']}\npages: {v['pages']}\nstatus: planned\n"+("state: 2026-12\n" if v['level'] in ('graduate','research') else '')+"```\n")
    elif cmd=="table":
        for sh,name in SHELVES.items():
            vs=[v for v in vols if v["code"][0]==sh]
            print(f"\n### {sh}: {name} ({len(vs)} volumes, {sum(v['pages'] for v in vs)} pages)\n")
            print("| Code | Title | Level | Year or grades | Pages | Prerequisites | Math 3.0 | Physics 3.0 |\n| --- | --- | --- | --- | --- | --- | --- | --- |")
            for v in vs:
                yg=str(v.get("year","")) or ", ".join(map(str,v.get("grades",[])))
                print(f"| {v['code']} | {v['title']} | {v['level']} | {yg} | {v['pages']} | {', '.join(v['prereqs'])} | {', '.join(x[6:] for x in v['math3'])} | {', '.join(x[9:] for x in v['phys3'])} |")

    elif cmd=="order":
        print(", ".join(order(vols)))
    elif cmd in ("paths","graph","phases","coverage"):
        by={v["code"]:v for v in vols}; ordr=order(vols); dep=dependents(vols,clo)
        pg=lambda cs: sum(by[c]["pages"] for c in cs)
        if cmd=="paths":
            print("| # | Reader | Goals | Codes | Volumes | Pages |\n| --- | --- | --- | --- | --- | --- |")
            for i,(r,g) in enumerate(PATHS):
                cs=path(g,vols,clo,ordr)
                print(f"| {i} | {r} | {', '.join(g)} | {', '.join(cs)} | {len(cs)} | {pg(cs):,} |")
        elif cmd=="graph":
            E=sum(len(v["prereqs"]) for v in vols); M=sum(len(v["math3"]) for v in vols)
            m3=sorted({x for v in vols for x in v["math3"]})
            depth={}
            for c in ordr: depth[c]=1+max([depth[p] for p in by[c]["prereqs"]],default=0)
            deep=max(ordr,key=lambda c:depth[c]); chain=[deep]
            while by[chain[-1]]["prereqs"]:
                chain.append(max(by[chain[-1]]["prereqs"],key=lambda p:depth[p]))
            sinks=[c for c in ordr if dep[c]==0]; srcs=[c for c in ordr if not by[c]["prereqs"]]
            print(f"- volumes {len(vols)}; chemistry edges {E}; math3 edges {M}; distinct math3 volumes {len(m3)}")
            print("- Math 3.0 volumes used:", ", ".join(x[6:] for x in m3))
            print("- Physics 3.0 volumes used:", ", ".join(sorted({x[9:] for v in vols for x in v["phys3"]})))
            print(f"- longest chain {depth[deep]}: "+" -> ".join(reversed(chain)))
            print(f"- sources {len(srcs)}: {', '.join(srcs)}")
            print(f"- sinks {len(sinks)}: {', '.join(sinks)}\n")
            print("| Code | Title | Level | Direct prerequisites | Depth | Dependents (all) |\n| --- | --- | --- | --- | --- | --- |")
            for c in ordr:
                v=by[c]; print(f"| {c} | {v['title']} | {v['level']} | {len(v['prereqs'])} | {depth[c]} | {dep[c]} |")
        elif cmd=="phases":
            def tab(cs):
                print("| Order | Volume | Pages | Dependents | Prerequisites |\n| --- | --- | --- | --- | --- |")
                for i,c in enumerate(cs,1):
                    v=by[c]; print(f"| {i} | {c} {v['title']} | {v['pages']} | {dep[c]} | {', '.join(v['prereqs'])} |")
                print(f"\nTotal: {len(cs)} volumes, {pg(cs):,} pages.\n")
            def wave(sel):
                cs=[c for c in ordr if sel(by[c])]
                # inside a phase: topological, with more dependents first
                out=[];seen=set()
                while cs:
                    ready=[c for c in cs if all(p in seen or p not in cs for p in by[c]["prereqs"])]
                    c=max(ready,key=lambda c:(dep[c],-ordr.index(c))); out.append(c); seen.add(c); cs.remove(c)
                return out
            for name,sel in [("Phases 1 and 2: year 1",lambda v:v.get("year")==1),("Phase 4: year 2",lambda v:v.get("year")==2),
                             ("Phase 5: year 3",lambda v:v.get("year")==3),("Phase 6: year 4",lambda v:v.get("year")==4),
                             ("Phase 7: graduate",lambda v:v["level"]=="graduate"),
                             ("Phase 8: research",lambda v:v["level"]=="research"),
                             ("School track",lambda v:v["level"] in ("elementary","middle","high"))]:
                print(f"### {name}\n")
                if name=="School track":   # written high school first, then middle, elementary, olympiad
                    cs=[c for c in ordr if sel(by[c])]; oly=["S24","S25"]
                    key=lambda c:({"high":0,"middle":1,"elementary":2}[by[c]["level"]], ordr.index(c))
                    tab(sorted([c for c in cs if c not in oly],key=key)+oly)
                else: tab(wave(sel))
        elif cmd=="coverage":
            f=lambda n,L:", ".join(link(by[c]) for c in ordr if n in by[c]["cas"] and by[c]["level"] in L) or "none"
            for g,(a,b) in CAS_GROUPS.items():
                print(f"### {g} (sections {a} to {b})\n\n| CA | Section | Undergraduate | Graduate | Research |\n| --- | --- | --- | --- | --- |")
                for n in range(a,b+1): print(f"| {n} | {CAS[n]} | {f(n,['undergraduate'])} | {f(n,['graduate'])} | {f(n,['research'])} |")
                print()
            print("Sections without a volume at a level, with the reason:\n")
            for (n,l),why in EXCEPTIONS.items(): print(f"- CA {n} {CAS[n]}, {l}: {why}")
    elif cmd=="volumes":
        from collections import Counter
        by={v["code"]:v for v in vols}; ordr=order(vols)
        T=lambda vs: sum(v["pages"] for v in vs)
        print("# All volumes\n")
        print("This file is generated from the master catalogue by `python3 tools/regen.py` (README.md, section \"The checks\"). Do not edit it by hand. It lists every volume of Chemistry 3.0 by level, and inside a level by shelf and code. Each code links to the plan of the volume in its shelf file.\n")
        print("## Totals\n\n| Level | Volumes | Pages |\n| --- | --- | --- |")
        for l in LEVELS:
            vs=[v for v in vols if v["level"]==l]; print(f"| {l} | {len(vs)} | {T(vs):,} |")
        print(f"| total | {len(vols)} | {T(vols):,} |\n")
        print("| Shelf | Volumes | Pages |\n| --- | --- | --- |")
        for sh,name in SHELVES.items():
            vs=[v for v in vols if v["code"][0]==sh]; print(f"| [{sh} {name}]({FILES[sh]}) | {len(vs)} | {T(vs):,} |")
        print("\n## Shelves by level\n")
        print("| Shelf | " + " | ".join(LEVELS) + " |\n| --- |" + " --- |"*len(LEVELS))
        for sh,name in SHELVES.items():
            c=Counter(v["level"] for v in vols if v["code"][0]==sh)
            print(f"| {sh} | " + " | ".join(str(c.get(l,"")) for l in LEVELS) + " |")
        for l in LEVELS:
            vs=[v for v in vols if v["level"]==l]
            print(f"\n## {l.capitalize()}\n")
            if l in ("elementary","middle","high"):
                print("| Code | Title | Grades | Prerequisites | Math 3.0 | Physics 3.0 | Pages |\n| --- | --- | --- | --- | --- | --- | --- |")
                for v in vs:
                    g=v["grades"]; gs=f"{g[0]} to {g[-1]}" if len(g)>1 else str(g[0])
                    print(f"| {link(v)} | {v['title']} | {gs} | {', '.join(v['prereqs']) or 'none'} | {', '.join(x[6:] for x in v['math3'])} | {', '.join(x[9:] for x in v['phys3'])} | {v['pages']} |")
            elif l=="undergraduate":
                for y in (1,2,3,4):
                    ys=[v for v in vs if v["year"]==y]
                    print(f"### Year {y} ({len(ys)} volumes, {T(ys):,} pages)\n")
                    print("| Code | Title | Prerequisites | Math 3.0 | Physics 3.0 | Pages |\n| --- | --- | --- | --- | --- | --- |")
                    for v in ys:
                        print(f"| {link(v)} | {v['title']} | {', '.join(v['prereqs'])} | {', '.join(x[6:] for x in v['math3'])} | {', '.join(x[9:] for x in v['phys3'])} | {v['pages']} |")
                    print()
            else:
                print("| Code | Title | Shelf | Prerequisites | Math 3.0 | Physics 3.0 | Pages |\n| --- | --- | --- | --- | --- | --- | --- |")
                for v in vs:
                    print(f"| {link(v)} | {v['title']} | {v['code'][0]} | {', '.join(v['prereqs'])} | {', '.join(x[6:] for x in v['math3'])} | {', '.join(x[9:] for x in v['phys3'])} | {v['pages']} |")
        print("\n## Reading order\n\nA topological order of the graph: every volume comes after all its prerequisites, and ties go to the lower level and year, then to the order of the catalogue. The reading paths of paths.md are taken from this order.\n")
        print(", ".join(ordr))
