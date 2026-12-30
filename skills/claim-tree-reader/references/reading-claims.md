# Reading a PatentRef claim tree

Field names below are the ones the PatentRef answers use. Source: https://patentref.io/docs/structure.html and https://patentref.io/llms-full.txt.

## Parts of a claim

- Independent claim: a claim that refers to no earlier claim. Dependent claim: a claim that refers back to one or more earlier claims, usually in its opening words ("The method of claim 5").
- depends_on: the claims a claim refers back to. depends_on_basis says where that came from: text (the claim's own opening words), field (the dependent field of the USPTO long-text file), field_body_reference, or none.
- category: method, apparatus, system, composition, crm (computer-readable medium), use, design, plant or other, read from the words of the preamble, or taken from the parent claim when a dependent claim's own preamble names none.
- preamble: the opening words before the transition.
- transition: the linking word as printed ("comprising", "consisting of", "wherein" and similar); transition.phrase is the word matched. MPEP 2111.03 explains how the USPTO reads common transition words; this skill reports the word and does not apply that reading.
- elements: the parts after the transition. An element's kind is element or wherein_clause.
- claim_refs: claim citations found in the text, with the claims they name (targets). references lists claims a claim cites outside its preamble.

## Terms

- A term mention is a noun phrase in a claim. role introduces means a new term ("a widget"); role refers means a reference back ("the widget", "said widget").
- A reference carries antecedent: the term_id of the earlier mention it was matched to, or null when the parser found none.
- match says how it was matched, in the API's order, from the closest kind of match down: exact, head, trim, prefix.
- found_in says where the earlier mention was found: same_claim, dependency_chain or cited_claim.
- Term keys (in briefs and the triage table) are the term in the patent's own words, lower case, with the last word made singular.

## Offsets and anchors

- start and end count Unicode code points into the claim's own text; text[start:end] is the part. A JavaScript client converts the offsets before slicing text that holds characters outside the Basic Multilingual Plane.
- Record page anchors: c<n> for claim n, c<n>-s<sequence> when a claim number repeats in the data, and c<n>-e<k>-<start>-<end> for element k of claim n. Example: https://patentref.io/p/10034028/#c1-e4-462-602.
- Part ids inside the tree: US<number>-c<n> for a claim, then -pre, -tr, -e<k>, -t<k> and -f<k> for its preamble, transition, elements, term mentions and flags.

## Parser flags

A flag records what the parser saw in the printed text and the data. It is not a finding that the patent is defective.

Flags on a claim:

- dependent_field_text_mismatch: the long-text dependent field and the claim's opening words name different claims.
- dependency_reference_in_body: the dependent field names claims that the text cites outside the preamble.
- dependent_field_unparsed: the dependent field could not be read.
- multiple_dependency: the claim depends on more than one claim.
- dependency_on_later_claim: the claim refers to a claim with a higher number.
- dependency_on_missing_claim: the claim refers to a claim number that is not in the claim set.
- self_dependency: the claim refers to itself.
- dependency_cycle: following depends_on loops back.
- claim_reference_outside_preamble: a claim citation appears after the preamble.
- reference_to_missing_claim: a cited claim number is not in the claim set.
- preceding_claims_reference: text such as "any preceding claim", read by position.
- claim_reference_letter_read_as_one: "claim l" read as claim 1.
- unparsed_claim_reference: a claim citation the parser could not resolve.
- empty_element: an element with no text.
- no_transition_found: no transition word was found.
- empty_preamble: nothing before the transition.
- empty_claim_text: the claim has no text.
- claim_number_text_mismatch: the printed number and the data's number differ.
- duplicate_claim_number: the same number appears twice.
- unmatched_reference: a "the" or "said" mention with no earlier mention found.

Flags on the patent:

- rows_reordered_by_claim_sequence: the claim rows were put back in claim order.
- repeated_claim_row: a claim row that repeats the number and text of the row just before it was read once (the flag names the copy and the row it repeats; PatentsView's claims file of 2020 repeats the last claim of utility patents granted 2020-04-07 to 2020-06-30).
- no_independent_claim: no claim reads as independent.
- no_claims: no claim text in the data.

## Versions

Each answer names structure_version (the shape of the tree), generator (the parser and its version), data_version and text_data_version. Quote them when you save or compare outputs, since a new parser version can move where a term ends.
