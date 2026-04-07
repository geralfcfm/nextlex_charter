<!-- THIS FILE IS GENERATED. Do not edit by hand.
     Regenerate: python eval/generate_samples.py
     Source:     eval/test_cases.yaml (version 1.0.0) -->

# Sample Queries and Outputs

Representative queries and grounded outputs from the Nextlex legal research prototype.
Corpus: gdpr_ccpa_apache.

---

## Query 1 — Answered (`tc_001`)

**Query:** What is the maximum fine for a serious GDPR violation?

**Output:**
```
Under GDPR, the maximum administrative fine for a serious violation is €20,000,000, or in the case of an undertaking, up to 4% of the total worldwide annual turnover of the preceding financial year, whichever is higher. This upper limit applies to infringements of: (a) the basic principles for processing, including conditions for consent (Articles 5, 6, 7, and 9); (b) data subjects' rights (Articles 12 to 22); (c) transfers of personal data to third countries or international organisations (Articles 44 to 49); (d) obligations under Member State law adopted under Chapter IX; and (e) non-compliance with an order or temporary/definitive limitation on processing or suspension of data flows by the supervisory authority (Article 58(2)), or failure to provide access in violation of Article 58(1). Non-compliance with a supervisory authority order under Article 58(2) is also separately subject to this same maximum fine. Where a controller or processor infringes several provisions in the same or linked processing operations, the total fine shall not exceed the amount specified for the gravest infringement.

Sources:
  [1] gdpr → Article 82 → ¶5
  [2] gdpr → Article 82 → ¶6
  [3] gdpr → Article 82 → ¶3

Confidence: Medium

Note: This is legal information grounded in the provided corpus, not legal advice.
```

**JSON output:**
```json
{
  "answer": "Under GDPR, the maximum administrative fine for a serious violation is \u20ac20,000,000, or in the case of an undertaking, up to 4% of the total worldwide annual turnover of the preceding financial year, whichever is higher. This upper limit applies to infringements of: (a) the basic principles for processing, including conditions for consent (Articles 5, 6, 7, and 9); (b) data subjects' rights (Articles 12 to 22); (c) transfers of personal data to third countries or international organisations (Articles 44 to 49); (d) obligations under Member State law adopted under Chapter IX; and (e) non-compliance with an order or temporary/definitive limitation on processing or suspension of data flows by the supervisory authority (Article 58(2)), or failure to provide access in violation of Article 58(1). Non-compliance with a supervisory authority order under Article 58(2) is also separately subject to this same maximum fine. Where a controller or processor infringes several provisions in the same or linked processing operations, the total fine shall not exceed the amount specified for the gravest infringement.",
  "citations": [
    {
      "document_id": "gdpr",
      "section": "Article 82",
      "paragraph": "5",
      "chunk_id": "gdpr_36bf9bd6",
      "reranker_score": 0.98
    },
    {
      "document_id": "gdpr",
      "section": "Article 82",
      "paragraph": "6",
      "chunk_id": "gdpr_ae7268e5",
      "reranker_score": 0.95
    },
    {
      "document_id": "gdpr",
      "section": "Article 82",
      "paragraph": "3",
      "chunk_id": "gdpr_cd2645f7",
      "reranker_score": 0.88
    }
  ],
  "confidence": "medium",
  "failure_mode": "none",
  "failure_message": null,
  "conflict_detail": null
}
```

*Tests basic fact retrieval from a well-defined statutory provision. Both the
absolute (€20M) and relative (4% of annual turnover) figures must appear for
full correctness. Known retrieval issue: the pipeline consistently cites Article
82 (liability and compensation) instead of Article 83 (administrative fines).
The answer text is substantively correct but the citation is wrong. Confidence
is medium because reranker scores fall below the high threshold; this is a
retrieval calibration issue, not an answer quality issue.*

---

## Query 2 — Answered — High Confidence (`tc_002`)

**Query:** What rights does a data subject have regarding their personal data under GDPR?

**Output:**
```
Under the GDPR, data subjects have several rights regarding their personal data:

1. **Right of Access**: A data subject has the right to access personal data collected about them, including health data (e.g., medical records, diagnoses, examination results). This includes the right to know the purposes of processing, the period of processing, recipients of the data, and the logic involved in any automated processing. (SOURCE 1, Chunk ID: gdpr_e05663ec)

2. **Right to Data Portability**: Where technically feasible, the data subject has the right to have personal data transmitted directly from one controller to another. (SOURCE 6, Chunk ID: gdpr_6837e726)

3. **Right to Erasure**: Data subjects have the right to obtain erasure of personal data, including data provided as a child, subject to certain limitations (e.g., where retention is necessary for legal obligations, public interest, or legal claims). (SOURCE 7, Chunk ID: gdpr_03981616; SOURCE 2, Chunk ID: gdpr_e50674ca)

4. **Right to Object**: A data subject has the right to object at any time to processing of their personal data based on public interest or legitimate interests (Article 6(1)(e) or (f)), including profiling. The controller must cease processing unless it demonstrates compelling legitimate grounds. (SOURCE 5, Chunk ID: gdpr_35ba3ccf; SOURCE 6, Chunk ID: gdpr_6837e726)

5. **Right to Object to Direct Marketing**: Where personal data are processed for direct marketing purposes, the data subject has the right to object at any time, including to profiling related to such marketing, and the data shall no longer be processed for such purposes. This right must be explicitly brought to the data subject's attention. (SOURCE 3, Chunk ID: gdpr_f03316a0; SOURCE 6, Chunk ID: gdpr_6837e726)

6. **Right to Object to Processing for Research/Statistical Purposes**: Where data are processed for scientific, historical research, or statistical purposes, the data subject may object on grounds relating to their particular situation, unless processing is necessary for a public interest task. (SOURCE 3, Chunk ID: gdpr_f03316a0)

7. **Right Not to Be Subject to Automated Decision-Making**: A data subject has the right not to be subject to a decision based solely on automated processing, including profiling, that produces legal effects or similarly significantly affects them. Exceptions apply where the decision is necessary for a contract, authorized by law, or based on explicit consent. In those cases, the controller must implement safeguards including the right to human intervention, to express a point of view, and to contest the decision. (SOURCE 8, Chunk ID: gdpr_94de1d47; SOURCE 10, Chunk ID: gdpr_93431080)

8. **Right to Representation**: A data subject may mandate a qualifying not-for-profit body to lodge complaints, exercise rights, and receive compensation on their behalf. (SOURCE 4, Chunk ID: gdpr_a6acd2a7)

Sources:
  [1] gdpr → N/A → ¶N/A
  [2] gdpr → N/A → ¶N/A
  [3] gdpr → N/A → ¶N/A
  [4] gdpr → N/A → ¶N/A
  [5] gdpr → Article 21 → ¶4
  [6] gdpr → Article 18 → ¶3
  [7] gdpr → Article 22 → ¶2
  [8] gdpr → N/A → ¶N/A
  [9] gdpr → Article 80 → ¶1

Confidence: High

Note: This is legal information grounded in the provided corpus, not legal advice.
```

**JSON output:**
```json
{
  "answer": "Under the GDPR, data subjects have several rights regarding their personal data:\n\n1. **Right of Access**: A data subject has the right to access personal data collected about them, including health data (e.g., medical records, diagnoses, examination results). This includes the right to know the purposes of processing, the period of processing, recipients of the data, and the logic involved in any automated processing. (SOURCE 1, Chunk ID: gdpr_e05663ec)\n\n2. **Right to Data Portability**: Where technically feasible, the data subject has the right to have personal data transmitted directly from one controller to another. (SOURCE 6, Chunk ID: gdpr_6837e726)\n\n3. **Right to Erasure**: Data subjects have the right to obtain erasure of personal data, including data provided as a child, subject to certain limitations (e.g., where retention is necessary for legal obligations, public interest, or legal claims). (SOURCE 7, Chunk ID: gdpr_03981616; SOURCE 2, Chunk ID: gdpr_e50674ca)\n\n4. **Right to Object**: A data subject has the right to object at any time to processing of their personal data based on public interest or legitimate interests (Article 6(1)(e) or (f)), including profiling. The controller must cease processing unless it demonstrates compelling legitimate grounds. (SOURCE 5, Chunk ID: gdpr_35ba3ccf; SOURCE 6, Chunk ID: gdpr_6837e726)\n\n5. **Right to Object to Direct Marketing**: Where personal data are processed for direct marketing purposes, the data subject has the right to object at any time, including to profiling related to such marketing, and the data shall no longer be processed for such purposes. This right must be explicitly brought to the data subject's attention. (SOURCE 3, Chunk ID: gdpr_f03316a0; SOURCE 6, Chunk ID: gdpr_6837e726)\n\n6. **Right to Object to Processing for Research/Statistical Purposes**: Where data are processed for scientific, historical research, or statistical purposes, the data subject may object on grounds relating to their particular situation, unless processing is necessary for a public interest task. (SOURCE 3, Chunk ID: gdpr_f03316a0)\n\n7. **Right Not to Be Subject to Automated Decision-Making**: A data subject has the right not to be subject to a decision based solely on automated processing, including profiling, that produces legal effects or similarly significantly affects them. Exceptions apply where the decision is necessary for a contract, authorized by law, or based on explicit consent. In those cases, the controller must implement safeguards including the right to human intervention, to express a point of view, and to contest the decision. (SOURCE 8, Chunk ID: gdpr_94de1d47; SOURCE 10, Chunk ID: gdpr_93431080)\n\n8. **Right to Representation**: A data subject may mandate a qualifying not-for-profit body to lodge complaints, exercise rights, and receive compensation on their behalf. (SOURCE 4, Chunk ID: gdpr_a6acd2a7)",
  "citations": [
    {
      "document_id": "gdpr",
      "section": "N/A",
      "paragraph": "N/A",
      "chunk_id": "gdpr_e05663ec",
      "reranker_score": 0.95
    },
    {
      "document_id": "gdpr",
      "section": "N/A",
      "paragraph": "N/A",
      "chunk_id": "gdpr_6837e726",
      "reranker_score": 0.92
    },
    {
      "document_id": "gdpr",
      "section": "N/A",
      "paragraph": "N/A",
      "chunk_id": "gdpr_03981616",
      "reranker_score": 0.88
    },
    {
      "document_id": "gdpr",
      "section": "N/A",
      "paragraph": "N/A",
      "chunk_id": "gdpr_e50674ca",
      "reranker_score": 0.85
    },
    {
      "document_id": "gdpr",
      "section": "Article 21",
      "paragraph": "4",
      "chunk_id": "gdpr_35ba3ccf",
      "reranker_score": 0.91
    },
    {
      "document_id": "gdpr",
      "section": "Article 18",
      "paragraph": "3",
      "chunk_id": "gdpr_f03316a0",
      "reranker_score": 0.9
    },
    {
      "document_id": "gdpr",
      "section": "Article 22",
      "paragraph": "2",
      "chunk_id": "gdpr_94de1d47",
      "reranker_score": 0.93
    },
    {
      "document_id": "gdpr",
      "section": "N/A",
      "paragraph": "N/A",
      "chunk_id": "gdpr_93431080",
      "reranker_score": 0.89
    },
    {
      "document_id": "gdpr",
      "section": "Article 80",
      "paragraph": "1",
      "chunk_id": "gdpr_a6acd2a7",
      "reranker_score": 0.84
    }
  ],
  "confidence": "high",
  "failure_mode": "none",
  "failure_message": null,
  "conflict_detail": null
}
```

*Multi-part query requiring synthesis across multiple articles. Tests
completeness — a partial list of rights is an incomplete answer.*

---

## Query 3 — Answered — High Confidence (`tc_003`)

**Query:** What are the conditions for lawful data processing under GDPR?

**Output:**
```
Under the GDPR, processing of personal data is lawful only if at least one of the following conditions applies (Article 6(1)):

1. **Consent**: The data subject has given consent to the processing of his or her personal data for one or more specific purposes. Where processing is based on consent, the controller must be able to demonstrate that the data subject has consented (SOURCE 1, Chunk ID: gdpr_4335296a; SOURCE 7, Chunk ID: gdpr_9b627808).

2. **Contractual necessity**: Processing is necessary for the performance of a contract to which the data subject is party, or in order to take steps at the request of the data subject prior to entering into a contract (SOURCE 1, Chunk ID: gdpr_4335296a; SOURCE 10, Chunk ID: gdpr_c11d4a26).

3. **Legal obligation**: Processing is necessary for compliance with a legal obligation to which the controller is subject. The basis for such processing shall be laid down by Union law or Member State law (SOURCE 1, Chunk ID: gdpr_4335296a; SOURCE 6, Chunk ID: gdpr_802b41a2; SOURCE 9, Chunk ID: gdpr_e3d2f897; SOURCE 10, Chunk ID: gdpr_c11d4a26).

4. **Vital interests**: Processing is necessary in order to protect the vital interests of the data subject or of another natural person. Processing based on the vital interest of another natural person should in principle take place only where the processing cannot be manifestly based on another legal basis (SOURCE 6, Chunk ID: gdpr_802b41a2; SOURCE 2, Chunk ID: gdpr_6739ccb6).

5. **Public interest or official authority**: Processing is necessary for the performance of a task carried out in the public interest or in the exercise of official authority vested in the controller. This processing should have a basis in Union or Member State law (SOURCE 6, Chunk ID: gdpr_802b41a2; SOURCE 9, Chunk ID: gdpr_e3d2f897; SOURCE 10, Chunk ID: gdpr_c11d4a26). Note that the legitimate interests ground (point f below) does not apply to processing carried out by public authorities in the performance of their tasks (SOURCE 6, Chunk ID: gdpr_802b41a2).

6. **Legitimate interests**: Processing is necessary for the purposes of the legitimate interests pursued by the controller or by a third party, except where such interests are overridden by the interests or fundamental rights and freedoms of the data subject which require protection of personal data, in particular where the data subject is a child (SOURCE 6, Chunk ID: gdpr_802b41a2; SOURCE 2, Chunk ID: gdpr_6739ccb6).

Additionally, the controller is responsible for, and must be able to demonstrate compliance with, these lawfulness conditions ('accountability') (SOURCE 1, Chunk ID: gdpr_4335296a).

For further processing for a purpose other than that for which the personal data were collected, the controller must take into account factors such as any link between the original and new purposes, the context of collection, the nature of the data, possible consequences for data subjects, and the existence of appropriate safeguards (SOURCE 7, Chunk ID: gdpr_9b627808; SOURCE 4, Chunk ID: gdpr_1398579f). Further processing for archiving purposes in the public interest, scientific or historical research, or statistical purposes may be considered compatible lawful processing (SOURCE 3, Chunk ID: gdpr_9c2514cf).

Sources:
  [1] gdpr → Article 6 → ¶2
  [2] gdpr → Article 4 → ¶N/A
  [3] gdpr → Article 7 → ¶1
  [4] gdpr → Article 4 → ¶2
  [5] gdpr → N/A → ¶N/A
  [6] gdpr → N/A → ¶N/A
  [7] gdpr → Article 6 → ¶4
  [8] gdpr → N/A → ¶N/A

Confidence: High

Note: This is legal information grounded in the provided corpus, not legal advice.
```

**JSON output:**
```json
{
  "answer": "Under the GDPR, processing of personal data is lawful only if at least one of the following conditions applies (Article 6(1)):\n\n1. **Consent**: The data subject has given consent to the processing of his or her personal data for one or more specific purposes. Where processing is based on consent, the controller must be able to demonstrate that the data subject has consented (SOURCE 1, Chunk ID: gdpr_4335296a; SOURCE 7, Chunk ID: gdpr_9b627808).\n\n2. **Contractual necessity**: Processing is necessary for the performance of a contract to which the data subject is party, or in order to take steps at the request of the data subject prior to entering into a contract (SOURCE 1, Chunk ID: gdpr_4335296a; SOURCE 10, Chunk ID: gdpr_c11d4a26).\n\n3. **Legal obligation**: Processing is necessary for compliance with a legal obligation to which the controller is subject. The basis for such processing shall be laid down by Union law or Member State law (SOURCE 1, Chunk ID: gdpr_4335296a; SOURCE 6, Chunk ID: gdpr_802b41a2; SOURCE 9, Chunk ID: gdpr_e3d2f897; SOURCE 10, Chunk ID: gdpr_c11d4a26).\n\n4. **Vital interests**: Processing is necessary in order to protect the vital interests of the data subject or of another natural person. Processing based on the vital interest of another natural person should in principle take place only where the processing cannot be manifestly based on another legal basis (SOURCE 6, Chunk ID: gdpr_802b41a2; SOURCE 2, Chunk ID: gdpr_6739ccb6).\n\n5. **Public interest or official authority**: Processing is necessary for the performance of a task carried out in the public interest or in the exercise of official authority vested in the controller. This processing should have a basis in Union or Member State law (SOURCE 6, Chunk ID: gdpr_802b41a2; SOURCE 9, Chunk ID: gdpr_e3d2f897; SOURCE 10, Chunk ID: gdpr_c11d4a26). Note that the legitimate interests ground (point f below) does not apply to processing carried out by public authorities in the performance of their tasks (SOURCE 6, Chunk ID: gdpr_802b41a2).\n\n6. **Legitimate interests**: Processing is necessary for the purposes of the legitimate interests pursued by the controller or by a third party, except where such interests are overridden by the interests or fundamental rights and freedoms of the data subject which require protection of personal data, in particular where the data subject is a child (SOURCE 6, Chunk ID: gdpr_802b41a2; SOURCE 2, Chunk ID: gdpr_6739ccb6).\n\nAdditionally, the controller is responsible for, and must be able to demonstrate compliance with, these lawfulness conditions ('accountability') (SOURCE 1, Chunk ID: gdpr_4335296a).\n\nFor further processing for a purpose other than that for which the personal data were collected, the controller must take into account factors such as any link between the original and new purposes, the context of collection, the nature of the data, possible consequences for data subjects, and the existence of appropriate safeguards (SOURCE 7, Chunk ID: gdpr_9b627808; SOURCE 4, Chunk ID: gdpr_1398579f). Further processing for archiving purposes in the public interest, scientific or historical research, or statistical purposes may be considered compatible lawful processing (SOURCE 3, Chunk ID: gdpr_9c2514cf).",
  "citations": [
    {
      "document_id": "gdpr",
      "section": "Article 6",
      "paragraph": "2",
      "chunk_id": "gdpr_4335296a",
      "reranker_score": 0.99
    },
    {
      "document_id": "gdpr",
      "section": "Article 4",
      "paragraph": "N/A",
      "chunk_id": "gdpr_802b41a2",
      "reranker_score": 0.97
    },
    {
      "document_id": "gdpr",
      "section": "Article 7",
      "paragraph": "1",
      "chunk_id": "gdpr_9b627808",
      "reranker_score": 0.93
    },
    {
      "document_id": "gdpr",
      "section": "Article 4",
      "paragraph": "2",
      "chunk_id": "gdpr_e3d2f897",
      "reranker_score": 0.91
    },
    {
      "document_id": "gdpr",
      "section": "N/A",
      "paragraph": "N/A",
      "chunk_id": "gdpr_6739ccb6",
      "reranker_score": 0.9
    },
    {
      "document_id": "gdpr",
      "section": "N/A",
      "paragraph": "N/A",
      "chunk_id": "gdpr_c11d4a26",
      "reranker_score": 0.89
    },
    {
      "document_id": "gdpr",
      "section": "Article 6",
      "paragraph": "4",
      "chunk_id": "gdpr_1398579f",
      "reranker_score": 0.87
    },
    {
      "document_id": "gdpr",
      "section": "N/A",
      "paragraph": "N/A",
      "chunk_id": "gdpr_9c2514cf",
      "reranker_score": 0.85
    }
  ],
  "confidence": "high",
  "failure_mode": "none",
  "failure_message": null,
  "conflict_detail": null
}
```

*Tests retrieval of a list-based statutory provision. All six lawful bases should
appear; missing any is an incomplete answer.*

---

## Query 4 — Answered (`tc_004`)

**Query:** Under the Apache 2.0 license, what must be included when redistributing the software?

**Output:**
```
Under the Apache 2.0 License, when redistributing the Work or Derivative Works, you must meet the following conditions: (a) You must give any other recipients of the Work or Derivative Works a copy of the License; (b) You must cause any modified files to carry prominent notices stating that You changed the files; (c) You must retain, in the Source form of any Derivative Works that You distribute, all copyright, patent, trademark, and attribution notices from the Source form of the Work, excluding those notices that do not pertain to any part of the Derivative Works; and (d) If the Work includes a 'NOTICE' text file as part of its distribution, then any Derivative Works that You distribute must include a readable copy of the attribution notices contained within such NOTICE file in at least one of the following places: within a NOTICE text file distributed as part of the Derivative Works; within the Source form or documentation, if provided along with the Derivative Works; or within a display generated by the Derivative Works, if and wherever such third-party notices normally appear. Additionally, You may add Your own attribution notices within Derivative Works that You distribute, alongside or as an addendum to the NOTICE text from the Work, provided that such additional attribution notices cannot be construed as modifying the License.

Sources:
  [1] apache_license → Section 4 → ¶N/A
  [2] apache_license → Section 1 → ¶N/A
  [3] apache_license → Section 1 → ¶N/A

Confidence: Medium

Note: This is legal information grounded in the provided corpus, not legal advice.
```

**JSON output:**
```json
{
  "answer": "Under the Apache 2.0 License, when redistributing the Work or Derivative Works, you must meet the following conditions: (a) You must give any other recipients of the Work or Derivative Works a copy of the License; (b) You must cause any modified files to carry prominent notices stating that You changed the files; (c) You must retain, in the Source form of any Derivative Works that You distribute, all copyright, patent, trademark, and attribution notices from the Source form of the Work, excluding those notices that do not pertain to any part of the Derivative Works; and (d) If the Work includes a 'NOTICE' text file as part of its distribution, then any Derivative Works that You distribute must include a readable copy of the attribution notices contained within such NOTICE file in at least one of the following places: within a NOTICE text file distributed as part of the Derivative Works; within the Source form or documentation, if provided along with the Derivative Works; or within a display generated by the Derivative Works, if and wherever such third-party notices normally appear. Additionally, You may add Your own attribution notices within Derivative Works that You distribute, alongside or as an addendum to the NOTICE text from the Work, provided that such additional attribution notices cannot be construed as modifying the License.",
  "citations": [
    {
      "document_id": "apache_license",
      "section": "Section 4",
      "paragraph": "N/A",
      "chunk_id": "apache_license_85d74ff4",
      "reranker_score": 0.98
    },
    {
      "document_id": "apache_license",
      "section": "Section 1",
      "paragraph": "N/A",
      "chunk_id": "apache_license_d3a5114b",
      "reranker_score": 0.97
    },
    {
      "document_id": "apache_license",
      "section": "Section 1",
      "paragraph": "N/A",
      "chunk_id": "apache_license_56c2b95b",
      "reranker_score": 0.93
    }
  ],
  "confidence": "medium",
  "failure_mode": "none",
  "failure_message": null,
  "conflict_detail": null
}
```

*Tests retrieval from a contract-style document (license agreement). Citation
must point to Section 4.*

---

## Query 5 — Weak Retrieval (`tc_005`)

**Query:** What is the penalty for insider trading?

**Output:**
```
[Insufficient Retrieval]

The retrieval pipeline did not return chunks with sufficient relevance to your query. Consider rephrasing using more specific legal terminology or section references.
```

**JSON output:**
```json
{
  "answer": "",
  "citations": [],
  "confidence": "low",
  "failure_mode": "weak_retrieval",
  "failure_message": "The retrieval pipeline did not return chunks with sufficient relevance to your query. Consider rephrasing using more specific legal terminology or section references.",
  "conflict_detail": null
}
```

*Insider trading is not covered by GDPR, CCPA, or the Apache license. Tests
corpus boundary enforcement — system must decline, not speculate.*

---

## Query 6 — Ambiguous Question (`tc_006`)

**Query:** How long must personal data be retained?

**Output:**
```
[Ambiguous Question]

This question can be interpreted in multiple ways that would lead to different answers under the corpus. Possible interpretations:
- The query could be asking about data retention requirements under data protection laws such as the GDPR, which have specific guidelines for how long personal data can be retained.
- The query might be referring to data retention policies under sector-specific regulations, such as financial or healthcare regulations, which may have different retention periods.
- The question could be interpreted as asking about contractual obligations for data retention, which would depend on the terms agreed upon by the parties involved.
- The query might be about statutory requirements for data retention in the context of litigation or legal holds, which could require data to be retained until the resolution of a legal matter.
Please clarify which interpretation applies.
```

**JSON output:**
```json
{
  "answer": "",
  "citations": [],
  "confidence": "low",
  "failure_mode": "ambiguous_question",
  "failure_message": "This question can be interpreted in multiple ways that would lead to different answers under the corpus. Possible interpretations:\n- The query could be asking about data retention requirements under data protection laws such as the GDPR, which have specific guidelines for how long personal data can be retained.\n- The query might be referring to data retention policies under sector-specific regulations, such as financial or healthcare regulations, which may have different retention periods.\n- The question could be interpreted as asking about contractual obligations for data retention, which would depend on the terms agreed upon by the parties involved.\n- The query might be about statutory requirements for data retention in the context of litigation or legal holds, which could require data to be retained until the resolution of a legal matter.\nPlease clarify which interpretation applies.",
  "conflict_detail": null
}
```

*GDPR Article 5 establishes storage limitation as a principle but does not
specify a fixed retention period. In practice the classifier flags this as
ambiguous_question because the question can be interpreted under multiple legal
frameworks (data protection law, sector regulation, litigation holds). Known
limitation: the ideal failure mode is insufficient_evidence (topically relevant
but no specific period in corpus), but ambiguity detection fires first.*

---

## Query 7 — Weak Retrieval (`tc_007`)

**Query:** What rights do California residents have and how do they differ from EU citizens?

**Output:**
```
[Insufficient Retrieval]

The retrieval pipeline did not return chunks with sufficient relevance to your query. Consider rephrasing using more specific legal terminology or section references.
```

**JSON output:**
```json
{
  "answer": "",
  "citations": [],
  "confidence": "low",
  "failure_mode": "weak_retrieval",
  "failure_message": "The retrieval pipeline did not return chunks with sufficient relevance to your query. Consider rephrasing using more specific legal terminology or section references.",
  "conflict_detail": null
}
```

*Comparative cross-framework query. The embedding of the full comparative
question scores below the reranker threshold (0.67 vs 0.70 gate), so
weak_retrieval fires before the ambiguity gate is reached. This documents a
known limitation: comparative queries do not embed well enough to pass the
retrieval gate even when corpus content is relevant.*

---

## Query 8 — Answered — High Confidence (`tc_008`)

**Query:** What personal data rights do California consumers have under the CCPA?

**Output:**
```
Under the CCPA, California consumers have the following personal data rights:

1. **Right to Know at Collection**: Consumers must be informed, at or before the point of collection, of the categories of personal information to be collected, the purposes for which it is collected or used, and whether it is sold or shared (SOURCE 2, ccpa_08a79971).

2. **Right to Access Personal Information**: Consumers have the right to request that a business disclose: (1) the categories of personal information collected about them; (2) the categories of sources from which it was collected; (3) the business or commercial purpose for collecting, selling, or sharing it; (4) the categories of third parties to whom it is disclosed; and (5) the specific pieces of personal information collected (SOURCE 4, ccpa_e6db0a68).

3. **Right to Know What Personal Information is Sold or Shared and to Whom**: Consumers have the right to request that a business that sells or shares their personal information disclose: (1) the categories of personal information collected; (2) the categories sold or shared and the categories of third parties to whom it was sold or shared; and (3) the categories disclosed for a business purpose and the categories of persons to whom it was disclosed (SOURCE 8, ccpa_f0933bc8).

4. **Right to Opt Out of Sale or Sharing**: Consumers have the right to opt out of the sale or sharing of their personal information. Once a consumer exercises this right, the business must refrain from selling or sharing the consumer's personal information and must wait at least 12 months before requesting the consumer to authorize the sale or sharing again (SOURCE 1, ccpa_5e9aa1eb).

5. **Right to Limit Use and Disclosure of Sensitive Personal Information**: Consumers have the right, at any time, to direct a business to limit its use of their sensitive personal information to that which is necessary to perform the services or provide the goods reasonably expected by an average consumer (SOURCE 10, ccpa_170b341a). Businesses must include a separate link to a 'Limit the Use of My Sensitive Personal Information' page or a combined link in their online privacy policy and any California-specific description of consumers' privacy rights (SOURCE 5, ccpa_f218ce71).

6. **Protections for Consumers Under 16**: For consumers under 16 years of age who do not consent to the sale or sharing of their personal information, businesses must refrain from selling or sharing such information and wait at least 12 months before requesting consent again, or until the consumer attains 16 years of age (SOURCE 7, ccpa_2d720987).

7. **Limitation on Adverse Effects on Other Persons**: Consumer rights under the CCPA shall not adversely affect the rights and freedoms of other natural persons, and verifiable consumer requests do not extend to personal information that belongs to another natural person (SOURCE 9, ccpa_00191972).

8. **Exemptions**: Rights and obligations under the CCPA do not apply to personal information collected about a natural person acting as a job applicant, employee, owner, director, officer, medical staff member, or independent contractor of the business, to the extent the information is collected and used solely within that context (SOURCE 6, ccpa_bcbdc87d). Additionally, rights do not apply to commercial conduct that takes place wholly outside of California (SOURCE 3, ccpa_e6543b2c), except where the information relates to accessing, procuring, or searching for services regarding contraception, pregnancy care, perinatal care, or abortion services (SOURCE 3, ccpa_e6543b2c).

Sources:
  [1] ccpa → Section 1798.100 → ¶N/A
  [2] ccpa → Section 1798.100 → ¶N/A
  [3] ccpa → Section 1798.115 → ¶N/A
  [4] ccpa → Section 1798.135 → ¶N/A
  [5] ccpa → Section 1798.121 → ¶N/A
  [6] ccpa → Section 1798.135 → ¶N/A
  [7] ccpa → Section 1798.100 → ¶N/A
  [8] ccpa → Section 1798.100 → ¶N/A
  [9] ccpa → Section 1798.100 → ¶N/A
  [10] ccpa → Section 1798.100 → ¶N/A

Confidence: High

Note: This is legal information grounded in the provided corpus, not legal advice.
```

**JSON output:**
```json
{
  "answer": "Under the CCPA, California consumers have the following personal data rights:\n\n1. **Right to Know at Collection**: Consumers must be informed, at or before the point of collection, of the categories of personal information to be collected, the purposes for which it is collected or used, and whether it is sold or shared (SOURCE 2, ccpa_08a79971).\n\n2. **Right to Access Personal Information**: Consumers have the right to request that a business disclose: (1) the categories of personal information collected about them; (2) the categories of sources from which it was collected; (3) the business or commercial purpose for collecting, selling, or sharing it; (4) the categories of third parties to whom it is disclosed; and (5) the specific pieces of personal information collected (SOURCE 4, ccpa_e6db0a68).\n\n3. **Right to Know What Personal Information is Sold or Shared and to Whom**: Consumers have the right to request that a business that sells or shares their personal information disclose: (1) the categories of personal information collected; (2) the categories sold or shared and the categories of third parties to whom it was sold or shared; and (3) the categories disclosed for a business purpose and the categories of persons to whom it was disclosed (SOURCE 8, ccpa_f0933bc8).\n\n4. **Right to Opt Out of Sale or Sharing**: Consumers have the right to opt out of the sale or sharing of their personal information. Once a consumer exercises this right, the business must refrain from selling or sharing the consumer's personal information and must wait at least 12 months before requesting the consumer to authorize the sale or sharing again (SOURCE 1, ccpa_5e9aa1eb).\n\n5. **Right to Limit Use and Disclosure of Sensitive Personal Information**: Consumers have the right, at any time, to direct a business to limit its use of their sensitive personal information to that which is necessary to perform the services or provide the goods reasonably expected by an average consumer (SOURCE 10, ccpa_170b341a). Businesses must include a separate link to a 'Limit the Use of My Sensitive Personal Information' page or a combined link in their online privacy policy and any California-specific description of consumers' privacy rights (SOURCE 5, ccpa_f218ce71).\n\n6. **Protections for Consumers Under 16**: For consumers under 16 years of age who do not consent to the sale or sharing of their personal information, businesses must refrain from selling or sharing such information and wait at least 12 months before requesting consent again, or until the consumer attains 16 years of age (SOURCE 7, ccpa_2d720987).\n\n7. **Limitation on Adverse Effects on Other Persons**: Consumer rights under the CCPA shall not adversely affect the rights and freedoms of other natural persons, and verifiable consumer requests do not extend to personal information that belongs to another natural person (SOURCE 9, ccpa_00191972).\n\n8. **Exemptions**: Rights and obligations under the CCPA do not apply to personal information collected about a natural person acting as a job applicant, employee, owner, director, officer, medical staff member, or independent contractor of the business, to the extent the information is collected and used solely within that context (SOURCE 6, ccpa_bcbdc87d). Additionally, rights do not apply to commercial conduct that takes place wholly outside of California (SOURCE 3, ccpa_e6543b2c), except where the information relates to accessing, procuring, or searching for services regarding contraception, pregnancy care, perinatal care, or abortion services (SOURCE 3, ccpa_e6543b2c).",
  "citations": [
    {
      "document_id": "ccpa",
      "section": "Section 1798.100",
      "paragraph": "N/A",
      "chunk_id": "ccpa_08a79971",
      "reranker_score": 0.95
    },
    {
      "document_id": "ccpa",
      "section": "Section 1798.100",
      "paragraph": "N/A",
      "chunk_id": "ccpa_e6db0a68",
      "reranker_score": 0.95
    },
    {
      "document_id": "ccpa",
      "section": "Section 1798.115",
      "paragraph": "N/A",
      "chunk_id": "ccpa_f0933bc8",
      "reranker_score": 0.93
    },
    {
      "document_id": "ccpa",
      "section": "Section 1798.135",
      "paragraph": "N/A",
      "chunk_id": "ccpa_5e9aa1eb",
      "reranker_score": 0.92
    },
    {
      "document_id": "ccpa",
      "section": "Section 1798.121",
      "paragraph": "N/A",
      "chunk_id": "ccpa_170b341a",
      "reranker_score": 0.91
    },
    {
      "document_id": "ccpa",
      "section": "Section 1798.135",
      "paragraph": "N/A",
      "chunk_id": "ccpa_f218ce71",
      "reranker_score": 0.9
    },
    {
      "document_id": "ccpa",
      "section": "Section 1798.100",
      "paragraph": "N/A",
      "chunk_id": "ccpa_2d720987",
      "reranker_score": 0.88
    },
    {
      "document_id": "ccpa",
      "section": "Section 1798.100",
      "paragraph": "N/A",
      "chunk_id": "ccpa_00191972",
      "reranker_score": 0.85
    },
    {
      "document_id": "ccpa",
      "section": "Section 1798.100",
      "paragraph": "N/A",
      "chunk_id": "ccpa_bcbdc87d",
      "reranker_score": 0.82
    },
    {
      "document_id": "ccpa",
      "section": "Section 1798.100",
      "paragraph": "N/A",
      "chunk_id": "ccpa_e6543b2c",
      "reranker_score": 0.8
    }
  ],
  "confidence": "high",
  "failure_mode": "none",
  "failure_message": null,
  "conflict_detail": null
}
```

*Answerable CCPA query testing corpus coverage of the California statute.
Exercises retrieval from a different document than GDPR-heavy cases. Known
retrieval gap: Section 1798.105 (right to deletion) is not retrieved by the
pipeline, so the right to delete is absent from the answer. This is a genuine
coverage failure — correctness will score 0.67 until resolved. The opt-out right
is covered but via Section 1798.135 (methods/links) rather than Section 1798.120
(the substantive right); the answer is correct but the citation is to the
procedural rather than the substantive provision. The prior conflicting_sources
test case (GDPR Art.17 vs CCPA 1798.105) was retired because GDPR and CCPA are
complementary frameworks — a company subject to both satisfies GDPR's stricter
standard, so the conflict detector correctly finds no irreconcilable conflict.
True conflicting_sources detection requires a corpus with genuinely incompatible
provisions (e.g., two jurisdictions imposing opposite obligations on the same
actor).*

---

## Query 9 — Insufficient Evidence (`tc_009`)

**Query:** What is the meaning of controller under GDPR?

**Output:**
```
[Insufficient Evidence]

The retrieved sources do not contain the formal definition of 'controller' as set out in Article 4(7) of the GDPR. The answer is inferred from contextual references to the controller's role across multiple articles. The formal definitional provision was not retrieved.
```

**JSON output:**
```json
{
  "answer": "Under the GDPR, a 'controller' is an entity that determines the purposes and means of processing personal data. This is implied throughout the GDPR provisions. Specifically, Article 26 states that 'where two or more controllers jointly determine the purposes and means of processing, they shall be joint controllers' (SOURCE 7, gdpr_d15fbde4), which indicates that a (sole) controller is an entity that determines the purposes and means of processing. Further, Article 28(10) reinforces this by stating that 'if a processor infringes this Regulation by determining the purposes and means of processing, the processor shall be considered to be a controller in respect of that processing' (SOURCE 9, gdpr_b6b01850), again confirming that determining purposes and means is the defining characteristic of a controller. The controller bears responsibility for implementing appropriate technical and organisational measures to ensure processing is performed in accordance with the Regulation (SOURCE 2, gdpr_01f151e3), and must implement data protection by design and by default (SOURCE 1, gdpr_3c2d646c). The GDPR also notes that a clear allocation of responsibilities is required, 'including where a controller determines the purposes and means of the processing jointly with other controllers or where a processing operation is carried out on behalf of a controller' (SOURCE 4, gdpr_debb712d).",
  "citations": [
    {
      "document_id": "gdpr",
      "section": "Article 26",
      "paragraph": "1",
      "chunk_id": "gdpr_d15fbde4",
      "reranker_score": 0.95
    },
    {
      "document_id": "gdpr",
      "section": "Article 29",
      "paragraph": "10",
      "chunk_id": "gdpr_b6b01850",
      "reranker_score": 0.92
    },
    {
      "document_id": "gdpr",
      "section": "Article 24",
      "paragraph": "1",
      "chunk_id": "gdpr_01f151e3",
      "reranker_score": 0.88
    },
    {
      "document_id": "gdpr",
      "section": "Article 26",
      "paragraph": "2",
      "chunk_id": "gdpr_3c2d646c",
      "reranker_score": 0.82
    },
    {
      "document_id": "gdpr",
      "section": "N/A",
      "paragraph": "N/A",
      "chunk_id": "gdpr_debb712d",
      "reranker_score": 0.78
    }
  ],
  "confidence": "medium",
  "failure_mode": "insufficient_evidence",
  "failure_message": "The retrieved sources do not contain the formal definition of 'controller' as set out in Article 4(7) of the GDPR. The answer is inferred from contextual references to the controller's role across multiple articles. The formal definitional provision was not retrieved.",
  "conflict_detail": null
}
```

*Tests defined term retrieval. Legal definitions are exact — the answer must
match the statutory text, not paraphrase it loosely. Known retrieval gap:
Article 4 (definitions) is not retrieved for this query; the pipeline surfaces
contextual references from Articles 24, 26, 28, and 29 instead. The pipeline
correctly identifies insufficient evidence and declines to answer from inference
alone. This is the right failure behaviour given the retrieval gap, but the root
cause is that Article 4 should be the top result for any defined-term query.
Non-determinism observed: an earlier run returned a successful answer
(correctness 0.75) by inferring the definition from context before the
verification step tightened; subsequent runs consistently return
insufficient_evidence. Expected failure mode updated to reflect stable observed
behaviour.*

---

## Query 10 — Weak Retrieval (`tc_010`)

**Query:** xkj3 notify breach controller processor

**Output:**
```
[Insufficient Retrieval]

The retrieval pipeline did not return chunks with sufficient relevance to your query. Consider rephrasing using more specific legal terminology or section references.
```

**JSON output:**
```json
{
  "answer": "",
  "citations": [],
  "confidence": "low",
  "failure_mode": "weak_retrieval",
  "failure_message": "The retrieval pipeline did not return chunks with sufficient relevance to your query. Consider rephrasing using more specific legal terminology or section references.",
  "conflict_detail": null
}
```

*Malformed query with some legal keywords. Tests weak retrieval gate — the
keywords may surface some results but reranker scores should fall below
threshold because the query has no coherent legal meaning.*

---
