
# DUAL USE LT + trailing zeros update

## Kas pataisyta

### 1. DUAL USE LT
Naudojamas dabartinis nacionalinis sąrašas pagal Nutarimo Nr. 512
2025-01-22 Nutarimo Nr. 26 redakciją:

2710 19
3818
6909
8420 10 81
8421
8424 89 40
8456 11 10
8479 89 70
8481
8483
8518 10
8524
8528

Todėl:
271019 -> DUAL USE LT
2710198400 -> DUAL USE LT
8421210009 -> DUAL USE LT

Jeigu tas pats kodas turi DUAL USE LV, pagrindinis statusas lieka DUAL USE LV.

### 2. Galiniai nuliai
Visose atnaujintose patikrose kodai laikomi sutampančiais,
jeigu skiriasi TIK praleistais galiniais nuliais.

Pvz.:
3818 = 381800
8548 = 854800
84314 = 8431400

Bet:
381 != 381800
2710 != 271019
8431 != 8431400

Tai apsaugo nuo per plataus klaidingo sutapimo.

## Į GitHub įkelti

- data/dual_use_lt_rules.json
- kodu_patikra/code_match.py
- kodu_patikra/dual_use_lt.py
- kodu_patikra/dual_use_lv.py
- kodu_patikra/engine.py
- tests/test_lt_and_zero_matching.py

Palikite esamus:
- data/dual_use_lv_rules.json
- data/manufacturers_rules.json
- kodu_patikra/manufacturers.py
- webapp.py
- Dockerfile
- templates/
- static/

Po Commit Render -> Deploy latest commit.
