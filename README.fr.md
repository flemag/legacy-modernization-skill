<div align="center">

<img src="docs/assets/banner.svg" alt="legacy-modernizer — modernize du code legacy avec un agent IA qui prouve le comportement d'abord" width="100%">

### Ne devine jamais ce que fait le vieux code. Prouve-le. Verrouille-le. Remplace-le pièce par pièce.

**Un skill d'agent qui force les agents de code IA à traverser une modernisation legacy guidée par les preuves :** scan déterministe d'abord, chaque règle métier numérotée et sourcée, comportement verrouillé par des tests de caractérisation *avant* toute réécriture, puis remplacement tranche par tranche derrière des flags — avec des portes vérifiées par machine entre les phases et une preuve d'équivalence à tolérance zéro avant la bascule.

[![Licence : MIT](https://img.shields.io/badge/Licence-MIT-blue.svg)](LICENSE)
[![Python 3.8+](https://img.shields.io/badge/Python-3.8%2B-yellow.svg)](#)
[![Tests](https://img.shields.io/badge/tests-93%20passing-brightgreen.svg)](#)
[![Agents](https://img.shields.io/badge/Claude%20Code%20·%20OpenCode%20·%20Cursor%20·%20Cline%20·%20Windsurf-supportés-informational.svg)](#installation)

[Démarrage rapide](#-démarrage-rapide) · [Pourquoi](#-pourquoi-ce-projet-existe) · [Workflow](#-comment-ça-marche) · [Cas d'école](examples/order-pricing-legacy/) · [Playbooks](playbooks/) · [English](README.md)

</div>

---

## ⚡ Démarrage rapide

```bash
# 1. Scanner un arbre legacy — bibliothèque standard uniquement, secrets masqués par emplacement
python3 scripts/legacy-scan.py --root chemin/vers/legacy --out reports --format both

# 2. Installer pour votre agent (un guide par hôte dans install/)
git clone https://github.com/flemag/legacy-modernization-skill.git ~/.claude/skills/legacy-modernizer
# OpenCode : ~/.config/opencode/skill/legacy-modernizer/
# Cursor/Cline/Windsurf : copier AGENTS.md dans votre projet

# 3. Demander la modernisation à l'agent — il commence par le cadrage (Phase 0), pas par réécrire
```

L'agent traverse ensuite six phases à portes. Il ne peut pas sauter une porte : `scripts/check-gates.py` renvoie un code non nul tant que les preuves n'existent pas.

## 🎯 Pourquoi ce projet existe

Un agent IA qui reçoit du code legacy échoue de trois façons prévisibles :

1. **Il réécrit trop vite**, avant d'avoir compris le flux de données réel.
2. **Il « corrige » des règles métier historiques** prises pour des bugs — arrondis spécifiques, exceptions clients, remises du mardi dans le département 59.
3. **Il casse la compatibilité** (dates, encodages, schémas) faute de tests de référence.

`legacy-modernizer` transforme chaque échec en règle d'arrêt (R1–R7) appliquée par des portes exécutables, pas par de simples recommandations.

**Ce qui fait la différence**

- **Les portes sont du code, pas de la prose.** `check-gates.py` refuse les transitions de phase sans artefacts, propriétaires, fixtures et tests verts.
- **Le comportement est prouvé avant d'être touché.** Golden master (Michael Feathers) + tests différentiels + shadow runs.
- **Les quirks ont des propriétaires.** Tout comportement étrange part dans un Quirk Ledger signé — préservé et testé jusqu'à décision humaine, jamais « nettoyé » en silence.
- **Chaque règle est traçable.** `BR-001`…`BR-N` en langage métier, chacune avec sa source `fichier:ligne`, chacune couverte par un test nommé.
- **Le contexte est budgété.** Un scan déterministe cartographie les hotspots d'abord : le skill tient sur un monolithe sans noyer la fenêtre de l'agent.
- **Le skill se teste lui-même.** Six scénarios d'évaluation comportementale (lecture seule, préservation des quirks, refus de porte, hygiène des secrets…) avec seuil de publication dans [`evals/`](evals/).

## 🔁 Comment ça marche

```mermaid
flowchart LR
  P0[Phase 0<br/>Cadrage] --> P1[Phase 1<br/>Archéologie<br/>lecture seule]
  P1 --> P2[Phase 2<br/>Règles métier<br/>BR-xxx + quirks]
  P2 --> P3[Phase 3<br/>Caractérisation<br/>golden master]
  P3 --> P4[Phase 4<br/>Découpage strangler<br/>flags + rollback]
  P4 --> P5[Phase 5<br/>Preuve<br/>différentiel + shadow]
```

| Phase | Livrable | Porte |
| --- | --- | --- |
| 0 Cadrage | `INTAKE-BRIEF.md` | périmètre, propriétaires, stack cible nommés |
| 1 Archéologie | `ARCHAEOLOGY-REPORT.md` + scan | lecture seule, hotspots, preuves `fichier:ligne` |
| 2 Extraction | `BUSINESS-RULES-CATALOG.md`, `QUIRK-LEDGER.md` | chaque règle sourcée et possédée |
| 3 Caractérisation | fixtures, plan | 100 % vert sur le code legacy |
| 4 Découpage | `MIGRATION-ROADMAP.md`, ADR | chaque lot : flag, rollback, parité |
| 5 Implémentation | code moderne, rapport shadow | 0 écart non accepté |

Les règles R1–R7 sont définies dans [SKILL.md](SKILL.md) et appliquées par [`scripts/check-gates.py`](scripts/check-gates.py).

## ⚖️ Avant / Après

| Sans ce skill | Avec legacy-modernizer |
| --- | --- |
| L'agent réécrit après un survol de quelques fichiers | Scan déterministe d'abord ; les hotspots guident la lecture |
| Les comportements étranges sont « nettoyés » en silence | Quirks journalisés, possédés, préservés jusqu'à décision |
| Aucune idée de ce que calculait l'ancien code | Catalogue `BR-001`…`BR-N` avec sources `fichier:ligne` |
| Nouveau code, nouveaux bugs, aucune référence | Fixtures golden master enregistrées depuis le code legacy lui-même |
| Bascule Big Bang le week-end | Lots verticaux derrière des flags, rollback exercé |
| « Faites-moi confiance, ça marche » | Preuve différentielle + shadow : 0 écart non accepté |

## 📦 Cas d'école

[`examples/order-pricing-legacy/`](examples/order-pricing-legacy/) est un cas complet et reproductible : un script legacy de tarification avec des pièges délibérés (remise du mardi, port Corse, TVA des avoirs, override belge, arrondi du prix unitaire avant multiplication), le scan et l'audit générés, douze fixtures golden, un remplacement moderne basé sur `Decimal`, et un rapport shadow prouvant une **parité exacte au centime, à tolérance zéro**.

## 🧭 Playbooks

Guides par stack dans [`playbooks/`](playbooks/), schéma validé (frontmatter + sections fixes, contrôlé par [`scripts/validate-skill.py`](scripts/validate-skill.py)) :

- PHP spaghetti → API moderne
- Macros VBA/Excel → application web
- Monolithe jQuery → UI réactive
- Java EE / .NET Framework → architecture propre
- Procédures stockées → couche applicative

## 🤖 Compatibilité

| Hôte | Point d'entrée | Guide |
| --- | --- | --- |
| Claude Code | Skill (`SKILL.md`) | [`install/claude-code.md`](install/claude-code.md) |
| OpenCode | Skill (`SKILL.md`) | [`install/opencode.md`](install/opencode.md) |
| Cursor | Règle projet depuis `AGENTS.md` | [`install/cursor.md`](install/cursor.md) |
| Cline | `AGENTS.md` à la racine | [`install/cline.md`](install/cline.md) |
| Windsurf | `.windsurfrules` depuis `AGENTS.md` | [`install/windsurf.md`](install/windsurf.md) |

## 🗂️ Structure du dépôt

- [`SKILL.md`](SKILL.md) — le cerveau du workflow (164 lignes, divulgation progressive)
- [`references/`](references/) — méthodologie chargée à la demande, budgétée par phase
- [`templates/`](templates/) — les livrables soumis aux portes
- [`scripts/`](scripts/) — `legacy-scan.py`, `excel-scan.py`, `check-gates.py`, `diff-behavior.py`, `validate-skill.py` (bibliothèque standard Python uniquement)
- [`examples/`](examples/) — la preuve avant/après complète
- [`evals/`](evals/) — suite d'évaluation comportementale
- [`playbooks/`](playbooks/) — guides de migration par stack

## 🤝 Contribuer

Voir [CONTRIBUTING.md](CONTRIBUTING.md) pour le schéma des playbooks, les exigences des exemples et les règles de commit. Les nouveaux playbooks (COBOL, Perl, AngularJS, Delphi…) et les cas réels sont particulièrement bienvenus.

## 📄 Licence

MIT — voir [LICENSE](LICENSE).
