# Notes on Vietnamese personal data law

These are notes by a non-lawyer, checked on 2026-12-30. **They are not legal advice.** A lawyer has to
answer the questions at the end before anyone other than the author is recorded.

Sources read in full or in the parts cited:

- **Law 91/2025/QH15** on Personal Data Protection, in force since 2026-01-01:
  [Official Gazette PDF](https://congbao.cdnchinhphu.vn/CongBaoCP/VanBan/2025/6/45578/57730-1-2025971-97291-2025-qh15.pdf)
- **Decree 356/2025/NĐ-CP**, which details the law:
  [National Law Portal](https://phapluat.gov.vn/legal-documents/187276)

## What the texts say, and what this project does

| Rule | Where | In this project |
|---|---|---|
| Personal data is information that identifies or helps identify a person | Law, Art. 2.1 | A voice recording is treated as personal data |
| An individual can be a "controller" | Law, Art. 2.7, 2.9 | The author has the duties, even without a company |
| Consent must be voluntary and informed: data type, purpose, controller, rights | Law, Art. 9.2 | Sections 1 to 5 of the form |
| Consent is given per purpose, and may not be tied to other purposes. Silence is not consent | Law, Art. 9.4 | Boxes A, B and C are separate and empty by default |
| It must be provable who agreed, when and to what. The controller keeps the consent and carries the burden of proof | Decree, Art. 6.1, 6.2 | Signed form or email, stored apart from the audio |
| No default consent | Decree, Art. 6.3 | No box is ticked in advance |
| For sensitive data, the person must be told that it is sensitive | Decree, Art. 6.4 | Section 2 and a separate confirmation |
| Withdrawal: answer in 2 working days, act in 15 days (20 with another processor); one extension of up to 15 days | Law, Art. 10; Decree, Art. 5.2 | Section 5 |
| Deletion: answer in 2 working days, act in 20 days (30 with another processor); one extension of up to 20 days | Decree, Art. 5.4 | Section 5 |
| Withdrawal does not affect processing done before the request | Law, Art. 10.4 | Published numbers stay; later versions leave the voice out |
| Biometric data is on the list of sensitive data | Decree, Art. 4.1.đ | See question 1 |

## Questions for a lawyer

1. **Is a voice recording "biometric data"?** The law defines it as data on physical attributes and
   individual, stable biological traits used to identify a person (Art. 31.2). The decree's list does not name voice. This project
   does not identify anyone by voice, but someone could. The form takes the stricter reading.
2. **Impact assessment.** Art. 21 asks the controller to file a processing impact assessment within 60
   days of the first processing. The exemptions in Art. 38 name small businesses, start-ups, household
   businesses and micro-enterprises. We found no exemption for a student or a hobby project. Does it
   apply, and what is the lightest correct way to do it?
3. **Hugging Face is a transfer abroad.** Art. 20.1 covers moving data stored in Vietnam to systems
   abroad and using platforms abroad. That calls for a transfer impact assessment, also within 60 days.
   A person sending *their own* data abroad is exempt (Art. 20.6.c). Does that cover the author's own
   voice, and could volunteers upload their own recordings?
4. **Withdrawal against an open licence.** CC BY 4.0 cannot be revoked for people who already have a
   copy. Is the warning in the form enough, or should shared audio use controlled access instead?
5. **Making voice data public.** Art. 16.5 asks whoever publishes personal data to monitor it and to
   prevent unauthorised access, copying and use, as far as they are able. How does that fit with an
   open licence that allows copying?
6. **Training.** Does box C need extra wording under the artificial intelligence rules (Law, Art. 30;
   Decree, Art. 10)?
7. **Volunteers outside Vietnam or under 18.** Version one excludes minors. Other countries' laws have
   not been checked.

## Until those are answered

- Only the author records, and the audio stays on the author's computer.
- `recordings/`, `consents/` and all audio formats are blocked in `.gitignore`.
- No public dataset is created.
