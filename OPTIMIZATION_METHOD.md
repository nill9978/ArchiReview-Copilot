# v9 Optimization Method

The optimizer:
1. generates many room-order candidates around the courtyard,
2. evaluates each using transparent criteria,
3. ranks the candidates,
4. returns the top three.

Criteria:
- required adjacency
- privacy / avoid-adjacency conflicts
- zoning logic
- social / garden-workshop logic
- approximate resident and staff walking distance
- daylight proxy

Search method:
Reproducible randomized search using a reported random seed.

Interpretation:
A high score means "better under the current rules and weights", not
"universally optimal architecture".
