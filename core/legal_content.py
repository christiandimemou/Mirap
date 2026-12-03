"""
Contenu initial des pages réglementaires (P15), repris des maquettes validées.
Chaque <h2> devient une entrée du sommaire. Les textes restent modifiables dans
l'administration (Pages) ; les éléments entre crochets sont à compléter par la MIRAP.
"""

LEGAL_PAGES = {
    # ------------------------------------------------------------------ Mentions légales
    "mentions-legales": {
        "title_fr": "Mentions légales",
        "title_en": "Legal notice",
        "body_fr": """
<h2>1. Éditeur du site</h2>
<p>Le site www.mirap.cm est édité par la <strong>Mission de Régulation des Approvisionnements des Produits de Grande Consommation (MIRAP)</strong>, établissement public de type particulier, doté de la personnalité juridique et de l’autonomie financière.<br>
Adresse : BP 13 712 Yaoundé — Cameroun<br>
Téléphone : (237) 699 71 28 75 / 670 08 00 35 / 620 25 16 09<br>
E-mail : mirap_cm@yahoo.fr</p>

<h2>2. Directeur de la publication</h2>
<p>M. BAMZOK NTOL Cyprien, Administrateur de la MIRAP.</p>

<h2>3. Conception et réalisation</h2>
<p>KAMASSOM Ariane &amp; Christian DIMEMOU, IT Managers et Développeurs web.</p>

<h2>4. Hébergement</h2>
<p>[Nom de l’hébergeur]<br>[Adresse et coordonnées de l’hébergeur]</p>

<h2>5. Propriété intellectuelle</h2>
<p>Le logo, la charte graphique, les textes, photographies, vidéos et documents publiés sur ce site sont la propriété de la MIRAP, sauf mention contraire. Toute reproduction, totale ou partielle, sans autorisation écrite préalable est interdite. Les communiqués officiels peuvent être repris par la presse en citant la source.</p>

<h2>6. Responsabilité</h2>
<p>La MIRAP s’efforce de publier des informations exactes et à jour. Les prix, dates et lieux des marchés sont donnés à titre informatif et peuvent être modifiés ; la date et l’heure de dernière mise à jour figurent sur chaque information. La MIRAP ne saurait être tenue responsable d’une interruption du site ou d’un usage inapproprié des informations publiées.</p>

<h2>7. Liens externes</h2>
<p>Le site peut contenir des liens vers d’autres sites (réseaux sociaux, partenaires). La MIRAP n’est pas responsable de leur contenu.</p>

<h2>8. Droit applicable</h2>
<p>Les présentes mentions sont régies par le droit camerounais. Voir aussi la <a href="/fr/confidentialite/">politique de confidentialité et de cookies</a> et les <a href="/fr/conditions-utilisation/">conditions d’utilisation</a>.</p>
""",
        "body_en": """
<h2>1. Website publisher</h2>
<p>The website www.mirap.cm is published by the <strong>Mission for the Regulation of Supplies of Essential Consumer Goods (MIRAP)</strong>, a special public body with legal personality and financial autonomy.<br>
Address: PO Box 13 712 Yaoundé — Cameroon<br>
Phone: (237) 699 71 28 75 / 670 08 00 35 / 620 25 16 09<br>
Email: mirap_cm@yahoo.fr</p>

<h2>2. Publication director</h2>
<p>Mr BAMZOK NTOL Cyprien, Administrator of MIRAP.</p>

<h2>3. Design and development</h2>
<p>KAMASSOM Ariane &amp; Christian DIMEMOU, IT Managers and Web Developers.</p>

<h2>4. Hosting</h2>
<p>[Host name]<br>[Host address and contact details]</p>

<h2>5. Intellectual property</h2>
<p>The logo, graphic charter, texts, photographs, videos and documents published on this website are the property of MIRAP, unless otherwise stated. Any reproduction, in whole or in part, without prior written permission is prohibited. Official press releases may be reproduced by the press provided the source is cited.</p>

<h2>6. Liability</h2>
<p>MIRAP strives to publish accurate and up-to-date information. Market prices, dates and locations are given for information purposes and may change; the date and time of the last update are shown on each item. MIRAP cannot be held liable for any interruption of the website or any inappropriate use of the information published.</p>

<h2>7. External links</h2>
<p>The website may contain links to other websites (social media, partners). MIRAP is not responsible for their content.</p>

<h2>8. Governing law</h2>
<p>This legal notice is governed by Cameroonian law. See also the <a href="/en/confidentialite/">privacy and cookie policy</a> and the <a href="/en/conditions-utilisation/">terms of use</a>.</p>
""",
    },
    # ------------------------------------------------------------------ Confidentialité et cookies
    "confidentialite": {
        "title_fr": "Politique de confidentialité et de cookies",
        "title_en": "Privacy and cookie policy",
        "body_fr": """
<h2>1. Responsable du traitement</h2>
<p>La MIRAP, BP 13 712 Yaoundé — Cameroun, est responsable des données personnelles collectées sur ce site. Contact : mirap_cm@yahoo.fr.</p>

<h2>2. Données collectées</h2>
<p>La MIRAP collecte uniquement les données nécessaires, avec votre consentement explicite :</p>
<ul>
<li>formulaire de contact et de signalement : nom, téléphone, e-mail, message, photo facultative ;</li>
<li>fiche d’inscription partenaire : identité, coordonnées, offre, pièces justificatives ;</li>
<li>mesure d’audience : données de navigation anonymisées.</li>
</ul>

<h2>3. Finalités</h2>
<p>Répondre à vos demandes, traiter les signalements, étudier les candidatures de partenaires et améliorer le site. Vos données ne sont jamais vendues ni utilisées à des fins commerciales.</p>

<h2>4. Durées de conservation</h2>
<table>
<thead><tr><th>Données</th><th>Durée</th></tr></thead>
<tbody>
<tr><td>Messages de contact et signalements</td><td>[durée à définir par la MIRAP]</td></tr>
<tr><td>Candidatures de partenaires</td><td>[durée à définir par la MIRAP]</td></tr>
<tr><td>Statistiques de visite</td><td>[durée à définir par la MIRAP]</td></tr>
</tbody>
</table>

<h2>5. Destinataires</h2>
<p>Seuls les agents habilités de la MIRAP ont accès aux données. L’accès aux candidatures est restreint aux personnes chargées de leur traitement.</p>

<h2>6. Vos droits</h2>
<p>Conformément à la réglementation camerounaise en vigueur, vous pouvez demander l’accès, la rectification ou la suppression de vos données en écrivant à mirap_cm@yahoo.fr ou via la page <a href="/fr/contact/">Contact</a>.</p>

<h2>7. Sécurité</h2>
<p>Le site est protégé par HTTPS ; l’espace d’administration utilise une double authentification ; les données sont sauvegardées chaque jour.</p>

<h2>8. Cookies</h2>
<p>Le site utilise des cookies nécessaires à son fonctionnement (choix de la langue, version légère) et, avec votre accord, des cookies de mesure d’audience.</p>
""",
        "body_en": """
<h2>1. Data controller</h2>
<p>MIRAP, PO Box 13 712 Yaoundé — Cameroon, is responsible for the personal data collected on this website. Contact: mirap_cm@yahoo.fr.</p>

<h2>2. Data collected</h2>
<p>MIRAP only collects the data it needs, with your explicit consent:</p>
<ul>
<li>contact and reporting form: name, phone, email, message, optional photo;</li>
<li>partner application form: identity, contact details, offer, supporting documents;</li>
<li>audience measurement: anonymised browsing data.</li>
</ul>

<h2>3. Purposes</h2>
<p>To answer your requests, process reports, review partner applications and improve the website. Your data is never sold or used for commercial purposes.</p>

<h2>4. Retention periods</h2>
<table>
<thead><tr><th>Data</th><th>Period</th></tr></thead>
<tbody>
<tr><td>Contact messages and reports</td><td>[period to be set by MIRAP]</td></tr>
<tr><td>Partner applications</td><td>[period to be set by MIRAP]</td></tr>
<tr><td>Visit statistics</td><td>[period to be set by MIRAP]</td></tr>
</tbody>
</table>

<h2>5. Recipients</h2>
<p>Only authorised MIRAP staff have access to the data. Access to applications is restricted to the people in charge of processing them.</p>

<h2>6. Your rights</h2>
<p>In accordance with the Cameroonian regulations in force, you may request access to, correction or deletion of your data by writing to mirap_cm@yahoo.fr or via the <a href="/en/contact/">Contact</a> page.</p>

<h2>7. Security</h2>
<p>The website is protected by HTTPS; the administration area uses two-factor authentication; data is backed up every day.</p>

<h2>8. Cookies</h2>
<p>The website uses cookies that are necessary for it to work (language choice, lite version) and, with your consent, audience measurement cookies.</p>
""",
    },
    # ------------------------------------------------------------------ Conditions d'utilisation
    "conditions-utilisation": {
        "title_fr": "Conditions générales d’utilisation",
        "title_en": "General terms of use",
        "body_fr": """
<h2>1. Objet</h2>
<p>Les présentes conditions encadrent l’utilisation du site de la MIRAP par tout visiteur. En naviguant sur le site, vous les acceptez.</p>

<h2>2. Accès au site</h2>
<p>Le site est accessible gratuitement, en français et en anglais, sur ordinateur, tablette et téléphone. Une version légère est proposée pour les connexions lentes. La MIRAP peut suspendre l’accès pour maintenance.</p>

<h2>3. Informations publiées</h2>
<p>Les prix, dates et lieux des marchés sont indiqués avec leur date et heure de mise à jour. Les prix affichés sont ceux pratiqués sur les sites de vente de la MIRAP ; le prix du marché ordinaire est une moyenne relevée par le Service des Marchés, donnée à titre indicatif.</p>

<h2>4. Bon usage du site</h2>
<p>Il est interdit de diffuser par l’intermédiaire du site des contenus faux, injurieux ou illicites, de tenter d’en perturber le fonctionnement ou de reproduire ses contenus sans autorisation.</p>

<h2>5. Formulaires et signalements</h2>
<p>Les informations transmises doivent être exactes. Un signalement de pénurie ou de hausse de prix est vérifié par la MIRAP avant toute publication, notamment dans la rubrique <a href="/fr/actualites/vrai-ou-faux/">Vrai ou Faux</a>.</p>

<h2>6. Espace partenaires</h2>
<p>L’envoi d’une candidature ne vaut pas acceptation. La MIRAP étudie chaque demande et informe le candidat de sa décision. Un partenaire n’apparaît dans l’annuaire qu’avec son accord.</p>

<h2>7. Application installable</h2>
<p>Le site peut être installé sur l’écran d’accueil d’un téléphone. Les pages consultées hors connexion peuvent ne pas refléter les dernières mises à jour.</p>

<h2>8. Modification des conditions</h2>
<p>La MIRAP peut modifier ces conditions à tout moment ; la date de mise à jour figure en haut de la page. Voir aussi les <a href="/fr/mentions-legales/">mentions légales</a>.</p>
""",
        "body_en": """
<h2>1. Purpose</h2>
<p>These terms govern the use of the MIRAP website by any visitor. By browsing the website, you accept them.</p>

<h2>2. Access to the website</h2>
<p>The website is available free of charge, in French and English, on computers, tablets and phones. A lite version is available for slow connections. MIRAP may suspend access for maintenance.</p>

<h2>3. Information published</h2>
<p>Market prices, dates and locations are shown with the date and time of their last update. The prices shown are those charged at MIRAP sales sites; the ordinary market price is an average recorded by the Markets Department, given for information only.</p>

<h2>4. Proper use of the website</h2>
<p>It is forbidden to use the website to spread false, abusive or unlawful content, to attempt to disrupt its operation or to reproduce its content without permission.</p>

<h2>5. Forms and reports</h2>
<p>The information submitted must be accurate. A report of a shortage or price increase is checked by MIRAP before any publication, in particular in the <a href="/en/news/fact-check/">True or False</a> section.</p>

<h2>6. Partners area</h2>
<p>Submitting an application does not mean it is accepted. MIRAP reviews each request and informs the applicant of its decision. A partner only appears in the directory with their consent.</p>

<h2>7. Installable application</h2>
<p>The website can be installed on a phone’s home screen. Pages viewed offline may not reflect the latest updates.</p>

<h2>8. Changes to the terms</h2>
<p>MIRAP may change these terms at any time; the date of the last update is shown at the top of the page. See also the <a href="/en/mentions-legales/">legal notice</a>.</p>
""",
    },
}
