# Content notes

Content was copied from https://laiglesiadelpueblo.org on 2026-12-13. The English pages (`/en/`) come from https://puebloschurch.org (copied 2026-12-13).
This file tracks what still needs the church's input and every wording change made to their text.

## Preguntas para la iglesia (questions for the church)

1. ✅ **Answered 2026-12-13: Sunday 12:00 p.m.** **English service time:** the home page says **12:00 p.m.** on Sunday, and the News page says **12:30 p.m.** On puebloschurch.org, the footer says 12:00 p.m., the Calendar page says 12:30 p.m. and Visit Us says "12:30am". The new site uses 12:00 p.m. (edit it in `data/site.json`). Which is right?
2. **Visítanos page** on the old site lists only Sunday 8 & 10 a.m. and Saturday 7 p.m. The Calendario page also lists a **Saturday 8:00 a.m. prayer service**, which the new site includes. Is it still held?
3. **Photo of Pastor Roberto Ruben Villarreal:** now uses a screenshot of a photo taken in the Radio Aleluya studio (added 2026-12-13). Please confirm the church is OK using it, and send the original file if you have it (sharper than a screenshot).
4. **Logos:** we're using the logo PNG from the current site. Please send the original files (SVG/AI/high-res PNG) and any brand colors.
5. **Photos:** real photos of services, worship, kids and ministries would make the site much warmer. The building photo is used now.
6. **Contact email:** forms go to `info@lidp.org` (found on the current site). Is that still monitored? Should prayer requests go elsewhere?
7. **Pueblo's Church (English ministry):** what short description should appear on the Ministries page?
8. **Events:** there is now an Events page (`/eventos/`, `/en/events/`). It is empty until events are added to `data/events.json` (see the README). Please send upcoming events: name, date, start/end time, place, a short description, and whether it is for the Spanish side, the English side or both.
9. **School and radio text** said "durante los últimos quince/trece años", which is out of date. The new text says "desde entonces". OK?
10. **News:** the second article's date reads "3 de julio del 201?" on the old site and was dropped. Know the year?
11. **Prayer page:** the old page was empty. The new intro text and Filipenses 4:6 were added. Please approve or change them.
12. **Prayer requests:** they go to `info@lidp.org`, and the form tells people so. Is there a pastors-only address for prayer requests? Set it as `prayer_email` in `data/site.json`. The checkbox now asks for confidential handling instead of promising "solo para los pastores".
13. **Name spelling:** the history page says "Roberto **Rubén** Villarreal"; the bios say "Ruben". Which is correct?
14. **Tú or usted?** The home page mixes "Conozca… su vida" (usted) with "Ven… te haremos bien" (tú). Should the site use one form throughout?
15. **Historia wording:** "El siguiente servicio las únicas personas allí eran…" reads better as "En el siguiente servicio, las únicas personas allí eran…". OK to change?
17. ✅ **Answered 2026-12-13: no longer held; removed from the site.** **Thursday online service:** puebloschurch.org lists "Thursdays Online: 7:00pm". The new site shows it (Spanish and English). Is it still held, and where do people watch it (Facebook, YouTube)?
18. ✅ **Answered 2026-12-13: Pastor Ruben is the Senior Pastor; both languages updated.** **Pastor Ruben's title:** the Spanish bio says he is **co-pastor** with his father; the English bio on puebloschurch.org says **Senior Pastor**. The English page uses "Senior Pastor" and the Spanish page "Co-pastor". Which is current?
19. **English pages:** the Pueblo's Church site had no text for Prayer, Visit or Events; those English pages were written new, translated from the Spanish pages. Please review them. The English History page combines the Pueblo's Church history with a translation of the Spanish history.
20. **puebloschurch.org:** once the English pages are approved, that domain could point to `/en/` on the new site. OK?
21. **Pueblo's Church logo:** the English pages use the white script logo and the tab icon from puebloschurch.org (added 2026-12-13). Please send the original files if you have them.
16. **Sermon videos:** the Spanish channel often has 2-3 uploads of the same sermon (Saturday live, Sunday 10 a.m. live, pre-recorded). The site keeps the newest one. Is there a version you prefer to show?

## Formularios (forms)

Contact and prayer forms currently open the visitor's email app with the message filled in (no server, nothing stored).
To receive submissions directly, pick a form service the church controls (for example Formspree, Basin, or Netlify Forms), then:
- set the form's `action` to the service URL and remove `data-mailto-form`,
- add the service's origin to `form-action` in the CSP (`src/layout.html`),
- have the security-auditor agent review it, since prayer requests are sensitive.

## Wording fixes made to the church's text (please approve)

### Lo que creemos
| Original | New | Why |
|---|---|---|
| "Tu palabra es una luz para mis pies y una luz a mi camino" | "Lámpara es a mis pies tu palabra, y lumbrera a mi camino" (Salmos 119:105, RVR1960) | Machine translation; replaced with the standard Spanish Bible text |
| "Cuanto más lo leemos, lo estudiemos y lo apliquemos, más reflejaremos nuestra vida más de Dios" | "Cuanto más la leemos, la estudiamos y la aplicamos, más reflejará nuestra vida a Dios" | Grammar |
| "detalles o detalles" | "detalles" | Repeated word |
| "Sostiene todo lo que está en Sus manos" | "Sostiene todo en Sus manos" | Clarity |
| "Sostensor" | "Sustentador" | Not a Spanish word |
| "JESUS CHRISTO" | "Jesucristo" | Spelling |
| "sólo hay camino a Dios" | "sólo hay un camino a Dios" | Missing word |
| "naturaleza de buceo" | "naturaleza divina" | Mistranslation ("divine" read as "diving") |
| "se sienta a la diemiyos de Dios Padre" | "se sienta a la diestra de Dios Padre" | Garbled word |
| "volverá … para aquellos … y establecer Su reinado" | "volverá … por aquellos …, y establecerá Su reinado" | Grammar |
| "dondequiera ir" | "dondequiera que vayamos" | Grammar |
| "con quien es" | "con quien Él es" | Clarity |
| "no descuidemos nuestro encuentro juntos" | "no dejando de congregarnos" (Hebreos 10:25, RVR1960) | Standard Bible text |
| "Es importante que nuestro crecimiento espiritual tenga comunión" | "Es importante para nuestro crecimiento espiritual tener comunión" | Grammar |
| "siempre es, … ayudarnos" | "siempre es, … para ayudarnos" | Grammar |

### Credo (Apostles' Creed)
| Original | New |
|---|---|
| "Sufrida bajo Poncio Pilato" | "padeció bajo Poncio Pilato" |
| "a juzgar a los rápidos y a los muertos" | "a juzgar a los vivos y a los muertos" ("quick" mistranslated) |
| "Se levantó de entre los muertos" / "Y se sienta" / "De ahí vendrá" | "resucitó…" / "y está sentado" / "desde allí vendrá" (standard Spanish wording) |

### Historia
- "Iglesia de Pueblo" → "La Iglesia del Pueblo" (consistent name)
- "pasando por su bicicleta" → "pasando en su bicicleta"
- Hechos 5:42: "enseñar y y predicar" → "enseñar y predicar"

### Pastores
- Pastor Roberto's bio: "la Royal Christian School de Pueblo" → "la Escuela Cristiana Real de Pueblo" (same name as elsewhere)

### Noticias
- The old summary said the English service is now at 12:30 p.m.; the new site fills in the current time from `data/site.json` (12:00 p.m.). See question 1.
- The Houston Chronicle photo is used only as the thumbnail for its own article, as on the old site. Don't reuse it elsewhere: the newspaper likely owns the copyright.

### English pages (from puebloschurch.org)
- What We Believe: "validity of the entire Bible" → "the validity…"; "only way to God" → "only one way"; "the opportunity eternal salvation" → "the opportunity of eternal salvation"; "its movement" (Holy Spirit) → "His movement"; small grammar fixes.
- Bible quotes on the English pages use the King James Version (public domain), so the wording is exact: Psalm 119:105, Romans 8:26 and Hebrews 10:25 were paraphrased on the old site; Philippians 4:6, Acts 2:47 and Acts 5:42 match the Spanish pages.
- Creed: "– The Apostles" → "— The Apostles' Creed".
- Pastor Ruben's bio: "Houston Texas" → "Houston, Texas"; split into two paragraphs. Pastor Roberto's English bio is translated from the Spanish one.
- Ministries: "For the last fifteen/thirteen years" → "Since then" (same as the Spanish pages, question 9).
- News: the Chronicle excerpts are replaced by a short summary in our own words, with a link to the article.
- Pastor Ruben's Spanish bio (confirmed by the church, 2026-12-13): "Co-pastor" → "Pastor principal"; "Actualmente es co-pastor de La Iglesia del Pueblo, junto con su padre" → "Actualmente es el pastor principal de La Iglesia del Pueblo y de Pueblo's Church".
