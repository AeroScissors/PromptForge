# Brief: pagination helper

1. `paginate(items, page, size)` returns `{ items, page, pages }`.
2. A partly filled last page counts as a page, so 21 items at size 10 is 3 pages.
3. `page` below 1 is treated as 1. `page` above the last page returns the last page.
4. `size` is capped at 100.
5. An empty list returns `pages: 1` and no items.
6. The 95th percentile response time stays under 50 ms with one million rows in production.
