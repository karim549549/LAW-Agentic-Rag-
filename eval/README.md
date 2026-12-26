# Evaluation set

60 questions: 40 for development and 20 held out for the final run.

- **Who wrote them:** Claude Code wrote 57 questions in the style of everyday ones, in Egyptian and formal Arabic and in English. Three come from public question lists, and their `source` field has the link.
- **Who checked the answers:** Claude Code set each expected article by reading the Gazette text. **No lawyer or other person has checked the labels yet.**
- **What this means:** the results show how the system behaves on this small set. They are not a measure of legal accuracy.

Three kinds of question:

| Kind | Correct behaviour |
|---|---|
| `answer` | Answers and cites an expected article |
| `clarify` | Asks for the missing fact |
| `refuse` | Says the loaded law does not cover it |

Some `clarify` questions could also be answered well by listing every case. The test still counts that as a miss.

To change the set, edit `build_questions.py` and run it.
