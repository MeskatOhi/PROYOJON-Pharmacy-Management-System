# Medicine catalog source

- Dataset: BDMedData, `BDMedData/allopathic.json`, Kaggle dataset version 5.
- Registry source described by the dataset authors: Bangladesh DGDA public registered products portal.
- Kaggle dataset DOI: https://doi.org/10.34740/kaggle/ds/8100082
- Dataset page: https://www.kaggle.com/datasets/shakibabsar42/bdmeddata-a-multi-therapeutic-medicine-dataset-bd
- Version 5 page modification date: 2025-08-28. This is version metadata, not a claim about the exact DGDA snapshot date.
- License shown on the Kaggle landing metadata: CC0: Public Domain.
- Source allopathic rows: 35,015.
- Rows missing one or more required fields: 3 excluded.
- Duplicate triples skipped after whitespace and case normalization: 2,423.
- Complete unique Human/Veterinary rows exported to the importable catalog: 32,552.
- Complete unique rows with the unclassified `Use for=R` value exported separately for review: 37 (one row identity also appears in the Human/Veterinary set and is retained only there).
- Importable file: `bdmeddata_allopathic_v5.csv`.
- Review file: `review_unclassified_use_v5.csv`.
- Exported fields only: Brand/Medicine Name, Manufacturer, Generic Name.
- Strength, dosage, retail price, and `Use for` were not imported as medicine fields.
- This is a sourced snapshot, not a guarantee that the catalog is complete or current. Check additions and changes against current DGDA/company information before use.
