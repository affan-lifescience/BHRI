BHRI — BioHealth & Research Intelligence
An independent life-science research platform for exploring biological knowledge, connecting public research databases, and supporting evidence-aware in-silico investigation.
� � �
Project status: BHRI is an evolving research and data-exploration platform. Features described below are limited to what is present in the repository. External database availability, API behaviour, provider terms, and deployment configuration may change.
Overview
BHRI brings together access to selected public life-science resources through a research-oriented interface. Its goal is to make it easier to move between scientific literature, genes, proteins, genome information, disease-related evidence, biological networks, and other contextual datasets.
The repository currently contains two complementary application paths:
Python research-search application — a lightweight standard-library web server, browser interface, source connectors, and tests.
Cloudflare Worker application — the deployed web application and server-side research-note workflow, including optional AI-provider integration and Cloudflare D1 storage.
These paths share the BHRI project direction, but they are separate implementations. Their endpoints, configuration, storage, and deployment requirements should not be assumed to be interchangeable.
Live application
Open the BHRI live demo
The live demo is deployed through Cloudflare Workers. Availability depends on the deployment and its configured bindings and secrets.
Research areas
BHRI is being developed around the following areas:
Literature discovery: finding relevant biomedical publications and following source records.
Gene research: exploring gene records and organism-specific information.
Protein research: retrieving protein records and functional annotations.
Genome context: exploring genomic locations and transcript-related information where supported by the relevant source integration.
Disease evidence: examining reported associations while distinguishing association from causation.
Molecular context: connecting genes, proteins, publications, pathways, networks, and structural resources.
Population and public-health context: placing molecular findings alongside relevant population-health indicators where data are available.
Research assistance: generating clearly labelled, source-grounded research notes through optional AI services in the Worker application.
BHRI is a research and learning aid. It is not a clinical decision-support system and must not be used to diagnose, predict an individual's health, or select treatment.
Data sources
The repository's source and reuse notes are maintained in SOURCES.md. They record the intended use and known terms for integrated or evaluated resources.
Examples documented there include:
Resource
Research context
NCBI Gene / ClinVar
Gene records and variant information
UniProt
Protein records and functional annotations
Europe PMC
Biomedical literature discovery
Ensembl
Genome positions and transcript context
Open Targets
Disease–target association evidence
STRING
Protein–protein association networks
AlphaFold DB / RCSB PDB
Predicted and experimental protein structures
GTEx
Tissue-expression context
ClinicalTrials.gov
Clinical-trial records
World Bank
Health and development indicators
Open-Meteo
Environmental and air-quality context
Wikimedia projects
General reference material and media, subject to item-level licences
The list above is not a guarantee that every source is available in every application path or on every deployment. Check SOURCES.md and the relevant connector implementation before relying on a source. Always review the source's current terms, attribution requirements, rate limits, and data-release date.
Architecture at a glance
                         BHRI
                          |
            +-------------+-------------+
            |                           |
   Python research-search         Cloudflare Worker
       application                 application
            |                           |
   +--------+--------+          +-------+--------+
   |        |        |          |                |
 Browser  JSON API  Connectors  Static assets   Worker API
                    |                           |
             Public data APIs              Cloudflare D1
                                                |
                                      Optional AI providers
Python application
The Python implementation uses the Python standard library:
app.py — HTTP server, API routing, and initial SQLite schema setup.
connectors.py — source connector classes, request handling, caching, and pagination.
index.html — browser interface.
schema.sql and data-model.sql — database/schema definitions.
test_app.py and test_model.py — Python tests.
render.yaml — deployment blueprint.
The currently documented search routes are:
GET /api/health
GET /api/search/literature?q=...
GET /api/search/protein?q=...
GET /api/search/gene?q=...
GET /api/search/genome?q=...
GET /api/search/health?q=...
A paginated response may include a next cursor. Pass that value back as the cursor query parameter to request the next page.
Known implementation note: the current Python README-level implementation describes in-memory connector caching and SQLite use for the source registry; it should not be represented as a durable research-results database without further implementation and verification.
Cloudflare Worker application
The Worker implementation is in _worker.js. It serves the deployed static assets and exposes a separate API backed by a Cloudflare D1 binding.
The Worker code currently includes:
GET /api/health — reports Worker-side configuration status.
GET /api/notes — returns the latest saved research notes.
POST /api/research/step — runs an owner-authorized research step for a supported organism.
The research-note workflow retrieves gene/protein and publication context, then can request a short evidence-based note from an available configured AI provider. The code is designed to label disease relationships as associations rather than proof of causation, request PMID citations, and identify citations returned by the model that were not present in the supplied paper set.
AI services are optional and depend on Cloudflare secrets. Do not put API keys in source files, commits, screenshots, or client-side code.
Run the Python application locally
Requirements
Python 3.10 or later
No third-party Python packages are required by the current implementation
Start the server
git clone https://github.com/affan-lifescience/BHRI.git
cd BHRI

python app.py
Open http://localhost:8000 in a browser.
Run the tests
python -m unittest -v test_app
python -m unittest -v test_model
The Worker test file is worker.test.mjs; it belongs to the JavaScript/Worker test path and is not run by Python's unittest command.
Configuration
The Python server supports these environment variables:
Variable
Default
Purpose
PORT
8000
Local HTTP server port
DB_PATH
bioresearch.db
SQLite database file path
Example:
PORT=8000 DB_PATH=bioresearch.db python app.py
Cloudflare deployment
The live demo uses Cloudflare Workers. The Worker expects its deployment resources to be configured in the Cloudflare environment, including the D1 database binding and any optional secrets used by enabled AI providers.
Deployment configuration is environment-specific. Consult the Cloudflare dashboard and the current Worker code before changing bindings or secrets. Keep all credentials in Cloudflare secrets; never commit them to this repository.
Testing and verification
The repository includes Python tests and a Worker test file:
test_app.py
test_model.py
worker.test.mjs
A successful local test run verifies only the code paths covered by those tests in that environment. It does not guarantee that every external provider is reachable, that every live deployment binding is configured, or that all remote data is current.
When reporting integration status, distinguish between:
a source being listed in documentation;
a connector being implemented;
a connection check passing;
a live query returning usable records; and
an end-to-end feature being verified in the deployed application.
Responsible research and data use
Follow the original provider's licence, attribution rules, API policies, and rate limits.
Preserve source identifiers and publication references where available.
Treat database associations as evidence to investigate, not proof of causation.
Treat AI-generated text as a draft for human review, not as verified scientific interpretation.
Check primary literature and original database records before citing a claim.
Do not submit personal, confidential, or identifiable health information.
Do not use BHRI outputs for diagnosis, treatment decisions, or other clinical decisions.
See SOURCES.md for the project's current source and reuse notes and SECURITY.md for security reporting guidance.
Development status and roadmap
BHRI is a work in progress. Areas for continued development include:
clearer separation and documentation of the Python and Worker application paths;
source-by-source integration tests and transparent connection-status reporting;
consistent record formats and provenance across data providers;
stronger persistence, observability, and deployment validation;
expanded documentation for API contracts, schemas, and data provenance;
improved research-note review, citation validation, and reproducibility.
Planned work should not be interpreted as already implemented functionality.
Repository structure
BHRI/
├── README.md
├── SECURITY.md
├── SOURCES.md
├── _worker.js
├── app.py
├── connectors.py
├── index.html
├── schema.sql
├── data-model.sql
├── render.yaml
├── test_app.py
├── test_model.py
└── worker.test.mjs
Contributing
Bug reports, reproducible issues, documentation improvements, and carefully scoped scientific-data integrations are welcome. Before proposing a new data source, review its terms of use, API policy, attribution requirements, and expected rate limits. Contributions should include tests where practical and should clearly state what has and has not been verified.
A dedicated contribution guide will be added as the project develops.
Maintainer
Affan Ahmad
GitHub: @affan-lifescience
Licence
No repository-wide open-source licence is currently declared in the root file listing. Until a licence is added, do not assume that the repository's code is available for unrestricted reuse. Third-party datasets and resources remain subject to their own licences and terms.
