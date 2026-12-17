# NutriCare • classroom demo

## Run the included model on Windows

1. Install Python 3.14 and Node.js 24 with npm. Ensure both are on PATH.
2. Select **Code > Download ZIP** on GitHub and extract the whole folder.
3. Double-click **Lecturer demo.cmd**. The first run needs internet to install dependencies. It builds the interface and uses a separate local SQLite database, `lecturer.db`. No MySQL setup, survey CSV or retraining is required.
4. Wait for Uvicorn to start, then open http://127.0.0.1:8011 in your browser. Keep the terminal open. Press Ctrl+C to stop.

For the original MySQL installation, continue using **Start NutriCare.cmd**.

| Account | Full name | Demo password |
|---|---|---|
| Administrator | Yvonne Mukabera | NutriDemo26! |
| Health worker | Alice Ineza | NutriDemo26! |

Choose Create account to register as a caregiver. Full name, Rwandan mobile number, district and a password of at least eight characters are required. Email is optional. Sign in with your full name or phone number (07… or +2507…), then your password. If your name matches multiple accounts, use your phone number or registered email. Staff can also use admin@nutricare.test or worker@nutricare.test. Phone and email ownership are not verified. Use fictional details on this local installation.

Caregivers have individual registries, including CSV imports and reports. Staff share the original registry. Existing children have not been assigned to individual caregivers. Administrator accounts manage user access. Public registration always creates a caregiver.

The administrator can manage accounts and archive or restore profiles. Both roles can register children, record visits, view histories and export reports. Sign out to switch accounts. Sessions expire after eight hours or a server restart.

## Lecturer walkthrough

1. Show the supplied notebook and train.py. Explain the corrected test_size keyword and stratified split.
2. Sign in. The initial 96 profiles are fictional. All their scores come from the SVM.
3. Register a fictional child using Female (2) and Kayonza. Check that Eastern Province appears automatically. Choose New assessment.
4. Use a fictional birth date 30 months ago. The form calculates age. Enter 9.5 kg and 80 cm. Predict risk should show approximately 88.3% (High). The preview does not save until you click Save assessment.
5. Open the saved row with its arrow to print or save as PDF. Record a second visit to demonstrate growth charts. Same-day visits appear in entry order on the chart.
6. Return to the dashboard. Under Reports switch between district, age group and province and export Excel. Counts are visits, including archived history. They are not prevalence estimates.

## Running in VS Code on this computer

Open the entire project folder via File > Open Folder. In Terminal > New Terminal (PowerShell) run:

```powershell
& ".\Start NutriCare.cmd"
```

Use http://127.0.0.1:8011 if already running. For a separate development session use Terminal > Run Task > NutriCare development, then open http://localhost:8012. This task rebuilds the frontend and starts FastAPI using the same MySQL data. Ctrl+C stops the development server. Run the task again to pick up edits.

## Search and age eligibility

Type all or part of a name or ID in Children or New assessment. Select the right child using the ID and district. New assessment only lists active children under five or those whose age still needs confirmation.

New registrations require a date of birth. Each data refresh recalculates completed months. At 60 months the profile appears in Aged out, and new SVM assessments stop. History stays available. Older records without a birth date show an estimate based on the most recent visit. Add the date via Edit child to make it exact. For a legacy record, entering 60 or more months during assessment and clicking Save age records the age without generating a score. The landing image is AI-generated.

## Districts

The read-only province is calculated from the district on both client and server using the [NISR administrative map](https://alpha.statistics.gov.rw/sites/default/files/documents/2025-04/Rwanda%20Vital%20Statistics%20Report%202024.pdf#page=17). The original sample profiles have fictional district assignments. For older user-entered profiles choose Edit child to supply the district. Previous visits with no known district remain unrecorded. New visits retain their own location even when a profile changes.

## Technical notes

- React, Tailwind, Recharts and Vite build the UI. FastAPI serves dist and the API on the same port. See /docs. SQLAlchemy connects to MySQL 8. A project-only MySQL process uses port 33317 and .local/desktop. This does not need a Windows service or an existing database password. Set MYSQLD for a different binary location or DATABASE_URL for an empty dedicated MySQL database. Never point at a production database.
- On this PC dependencies are already installed. For a fresh Windows copy use Python 3.14, Node 24 and MySQL Server 8.0. Run the following in PowerShell in this directory.

```powershell
python -m pip install --target .packages -r requirements.txt
npm.cmd ci
npm.cmd run build
$env:PYTHONPATH='.packages'
python test_demo.py
```

- The app loads `nutricare_svm.joblib` directly. Review [the original training notebook](nutricare-svm-model%20%281%29.ipynb) without running it. Its Kaggle data path and saved outputs are from the original environment. Only retraining with `train.py` requires the original survey CSV, which is excluded. Only load trusted Joblib files.
- The training script mirrors the supplied notebook, including partially observed labels. 1,588 records, 318 held out, C=10, gamma=0.1, F1=0.8769, ROC-AUC=0.9338, accuracy=0.8994 for SVC.predict. The app uses predict_proba with experimental cutoffs 0.4 and 0.7. With a 0.4 binary threshold the held-out recall was 0.9127. The categories describe model confidence for the current combined stunting/wasting label, not clinical severity or future risk. These held-out metrics describe the original survey model only. New scores use the mean of model probabilities across all 11 historical locations, so current addresses don't affect the score. Existing scores are unchanged. The new averaging rule has not been evaluated on the held-out set. Sex coding 1 male and 2 female is an unverified demo assumption.
- Use fictional profiles only. Local demo passwords are for local testing only. Do not publish the app or share .local, database files, credentials or survey records. The local database can stay running when the API closes. Test_demo.py uses isolated temporary SQLite storage.
- After UI edits run npm.cmd run build and refresh the browser. To stop the foreground API use Ctrl+C.

## CSV assessment

Sign in and open CSV assessment. Download the 100-child sample or blank template, choose a .csv file, select Assess CSV and download the results before leaving the page. Both roles can use this feature. Up to 1,000 children and 1 MB per upload. The backend reads UTF-8 comma-separated text. Valid rows register children and scored visits automatically. Aged-out children are registered without a scored visit. Review rows are skipped. Existing children can be matched by NC- number or their original external child_id. Keep the same child_id across uploads. Without one, changed rows create separate profiles. Equivalent rows with the same ID and measurements are skipped on repeat uploads. Supply a unique visit_id for a genuinely separate visit with identical measurements. The visit date is the import date. Files processed before this feature need to be uploaded again. Use fictional data.

Required headings are name, sex (Male or Female), age_months (whole months), weight_kg, height_cm and district. Province is derived from the current district. Other columns are preserved except the generated fields province, score_percent, status and notes. Scores are percentages on the 0–100 scale. Aged out and Needs review rows have no prediction. Spreadsheet formula-like values are prefixed with an apostrophe for safe export.

The 100 fictional records represent all 30 districts. With the supplied SVM the expected counts are 62 low, 21 moderate, 12 high and 5 aged out. NutriCare-review-examples.csv additionally tests a missing weight and an unknown district. Use python test_batch.py with PYTHONPATH set to .packages to verify results and regenerate NutriCare-100-results.csv.

