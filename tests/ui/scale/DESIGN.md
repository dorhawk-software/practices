---
name: ACME board
spacing:
  hair: "2px"
  tight: "6px"
  row: "8px"
  card: "16px"
  page: "24px"
rounded:
  control: "6px"
  card: "8px"
---

The scale the boards in tests/ui/scale are measured against.

## Do's and Don'ts

- **Do** space with `hair`, `tight`, `row`, `card` and `page`, by name.
- **Don't** space with a number between `hair`, `tight`, `row`, `card` and `page`.
- **Do** round controls with `control` and cards with `card`.
- **Don't** round a control or a card with any other radius than `control` and `card`.

## Known gaps

None.
