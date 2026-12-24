# 🧭 Guide GPS — Démo locale OmniPilot : connexion, panier et checkout (commande non finalisée)

- **Site :** http://127.0.0.1:8765
- **Chemin :** Connexion > Connexion > Username > Connexion > Password > Connexion > Login > Catalogue > Produits > Catalogue > Add to cart > Panier > Panier > Checkout > Checkout > First Name > Checkout > Last Name > Checkout > Zip/Postal Code > Checkout > Continue > Checkout > Récapitulatif > Checkout > Finish
- **Généré le :** 2026-12-20T23:30:11.277996+00:00
- **Par :** OmniPilot Support Agent (Venoth RAJASEKARAN)

## Étapes

1. **Ouvrez** la page de connexion (http://127.0.0.1:8765)
   - Chemin : `Connexion`
   - Page : http://127.0.0.1:8765/
   - Détail : Titre de la page : OmniPilot Demo Shop — Connexion
2. **Remplissez** le champ « Username » avec votre identifiant
   - Chemin : `Connexion > Username`
   - Page : http://127.0.0.1:8765/
3. **Remplissez** le champ « Password » (valeur masquée)
   - Chemin : `Connexion > Password`
   - Page : http://127.0.0.1:8765/
   - Détail : Mot de passe lu depuis .env, jamais journalisé.
4. **Cliquez sur** le bouton « Login »
   - Chemin : `Connexion > Login`
   - Page : http://127.0.0.1:8765/inventory.html
   - Détail : Session (cookies) sauvegardée pour les prochains parcours.
5. **Repérez** le premier produit du catalogue : « Sauce Labs Backpack »
   - Chemin : `Catalogue > Produits`
   - Page : http://127.0.0.1:8765/inventory.html
6. **Cliquez sur** « Add to cart » sous le Sauce Labs Backpack
   - Chemin : `Catalogue > Add to cart`
   - Page : http://127.0.0.1:8765/inventory.html
7. **Cliquez sur** l'icône panier en haut à droite
   - Chemin : `Panier`
   - Page : http://127.0.0.1:8765/cart.html
8. **Cliquez sur** le bouton « Checkout »
   - Chemin : `Panier > Checkout`
   - Page : http://127.0.0.1:8765/checkout-step-one.html
9. **Remplissez** le champ « First Name » : Venoth
   - Chemin : `Checkout > First Name`
   - Page : http://127.0.0.1:8765/checkout-step-one.html
10. **Remplissez** le champ « Last Name » : RAJASEKARAN
   - Chemin : `Checkout > Last Name`
   - Page : http://127.0.0.1:8765/checkout-step-one.html
11. **Remplissez** le champ « Zip/Postal Code » : 75001
   - Chemin : `Checkout > Zip/Postal Code`
   - Page : http://127.0.0.1:8765/checkout-step-one.html
12. **Cliquez sur** le bouton « Continue »
   - Chemin : `Checkout > Continue`
   - Page : http://127.0.0.1:8765/checkout-step-two.html
13. **Repérez** le total affiché : « Total: 32,39 € »
   - Chemin : `Checkout > Récapitulatif`
   - Page : http://127.0.0.1:8765/checkout-step-two.html
14. **⛔ Action critique bloquée (confirmation requise) :** le bouton « Finish » (finalisation de commande)
   - Chemin : `Checkout > Finish`
   - Page : http://127.0.0.1:8765/checkout-step-two.html
   - Détail : Action critique détectée et bloquée faute de confirmation explicite. Action critique refusée/non confirmée : Finish (action critique (high) : mot-clé critique « finish » détecté)
   - Capture : `/home/hatch/workspace/omnipilot-support-agent/data/screenshots/run-1-avant-finish.png`

---
Guide généré automatiquement à partir d'un parcours réel de l'agent. Les actions critiques (envoi, paiement, suppression, validation définitive) ne sont jamais exécutées sans confirmation explicite.
