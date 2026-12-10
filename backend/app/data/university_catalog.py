"""
Verified University and Course Catalog for Learn Overseas Right Fit AI Assistant.
Every record contains strict course-level requirements, live currency conversion, deadlines,
and source provenance metadata ingested directly from:
  1. QS_World_Universities_And_Courses_Complete.csv
  2. edvoy data.csv
  3. SI-Uk_cleaned.csv
All mock data eliminated.
"""

from app.services.csv_catalog_loader import CSVCatalogLoader

# Load authentic universities and courses from verified CSV files
SAMPLE_UNIVERSITIES = CSVCatalogLoader.load_catalog()
