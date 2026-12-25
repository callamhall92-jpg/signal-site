# To review

## Firm page bar: lower from 8 contracts to 5?

Asked for by the owner on 25 December 2026.

- Firm pages (`/suppliers/<firm>/`) are offered to Google only for firms with 8 or more public contracts
  (`SUPPLIER_INDEX_MIN` in `extras.py`). Smaller firms keep a page, marked not for indexing and left out of the sitemap.
- The bar was set on 17 December 2026 because Google crawled the small pages and did not index them.
- On 25 December 2026 every firm page gained four sections: contracts ending soon, size and pace, specialist work and
  rival firms. About 400 firms have 5 to 7 contracts and would become indexable if the bar dropped to 5.
- Decide after Search Console shows how Google treats the richer pages: mid-January 2027 at the earliest. Look at
  whether indexed firm pages kept or gained impressions and clicks, and whether "crawled, not indexed" fell.
- If the evidence is good, change `SUPPLIER_INDEX_MIN` to 5, run the tests, and watch indexing for two weeks.
