# Sorties d’inférence compilées — artefacts provider par session

Mondes, critiques et plans issus d’appels réels des cycles 1-8, tels que compilés dans les états moteur (les registres des cycles 1-7 ont été purgés entre les courses).

## Session `cb527d4f` (stage lot74) — La ville de Gral

### providerWorldFoundry

```json
{
 "version": "provider_world_foundry_v1",
 "pillars": [
  "Les institutions agissent par procédures, moyens limités et réputation ; elles peuvent se tromper, se contredire ou céder sous la pression.",
  "Les déplacements, les ressources, le droit et la chaîne de conservation des preuves imposent des contraintes concrètes aux enquêtes.",
  "Les ordres cachés sont des réseaux humains : leur influence repose sur des relations, des accès et des décisions plausibles, jamais sur le surnaturel."
 ],
 "invariants": [
  "Le monde obéit aux lois physiques ordinaires ; aucune magie ni cause surnaturelle n’est établie.",
  "Les lois, transports, communications et usages quotidiens restent ceux d’un contexte moderne, sauf fait ultérieur explicite.",
  "Une accusation n’est pas une preuve : provenance, corroboration, compétence juridique et risques de divulgation comptent.",
  "Les organismes et groupes ont des intérêts, des capacités et des limites ; aucun ne peut mobiliser instantanément des moyens illimités.",
  "Les trois lieux de départ sont des noms retenus, pas une autorisation d’inventer leur relief, leur climat, leur hydrologie ou leur infrastructure."
 ],
 "factions": [
  {
   "name": "Cellule de coordination de Fizi",
   "agenda": "Faire circuler l’information entre services locaux et maintenir une réponse publique cohérente aux incidents qui touchent le bassin.",
   "pressure": "Effectifs et compétences sont répartis entre plusieurs organismes ; partager un dossier peut accélérer le travail, mais expose les responsables aux erreurs de procédure et aux fuites."
  },
  {
   "name": "Cercle des Veilleurs du Registre",
   "agenda": "Protéger discrètement des archives, des témoignages et des personnes qui pourraient révéler des arrangements anciens entre intérêts privés et institutions.",
   "pressure": "Le réseau n’a ni autorité légale ni ressources illimitées. Ses membres doivent choisir ce qu’ils vérifient, à qui ils font confiance et quelles traces ils laissent."
  },
  {
   "name": "Consortium des concessions",
   "agenda": "Préserver ses contrats, ses accès et sa réputation en maîtrisant les coûts politiques et commerciaux des différends locaux.",
   "pressure": "Ses leviers sont des contrats, des intermédiaires, des conseils juridiques et l’accès à certains dossiers ; une action trop visible peut attirer contrôle administratif, presse et partenaires méfiants."
  },
  {
   "name": "Collectif des riverains de Fizi",
   "agenda": "Obtenir des réponses vérifiables et une représentation durable dans les décisions qui affectent leurs usages et leurs moyens de subsistance.",
   "pressure": "Les membres n’ont pas tous les mêmes priorités ni le même accès aux autorités. Une mobilisation publique peut faire avancer une demande tout en exposant des témoins ou en fragilisant des emplois."
  }
 ],
 "geography": [
  {
   "name": "Bassin de Fizi",
   "pressure": "Le nom indique un espace de référence local, mais sa nature physique et ses limites ne sont pas établies. Pour l’enquête, cartes, titres fonciers et définitions administratives peuvent ne pas coïncider ; personne ne peut en tirer une propriété géographique non vérifiée.",
   "economyInputs": [],
   "routes": [
    {
     "to": "Parc de Fizi",
     "distance": "liaison locale à déterminer selon le réseau de voirie et les accès réels",
     "unexplored": false
    },
    {
     "to": "Cité de Fizi",
     "distance": "liaison locale à déterminer selon le réseau de voirie et les accès réels",
     "unexplored": false
    }
   ]
  },
  {
   "name": "Parc de Fizi",
   "pressure": "Espace nommé dont le statut, les usages, les horaires et les gestionnaires restent à préciser. La différence entre propriété, entretien et contrôle quotidien peut devenir un enjeu de témoignage ou d’accès.",
   "economyInputs": [],
   "routes": [
    {
     "to": "Bassin de Fizi",
     "distance": "liaison locale à déterminer selon le réseau de voirie et les accès réels",
     "unexplored": false
    },
    {
     "to": "Cité de Fizi",
     "distance": "liaison locale à déterminer selon le réseau de voirie et les accès réels",
     "unexplored": false
    }
   ]
  },
  {
   "name": "Cité de Fizi",
   "pressure": "Lieu nommé dont la forme urbaine et la population ne sont pas établies. Les services, associations, entreprises et habitants peuvent conserver des versions différentes d’un même événement, sans qu’aucune version ne soit automatiquement fiable.",
   "economyInputs": [],
   "routes": [
    {
     "to": "Bassin de Fizi",
     "distance": "liaison locale à déterminer selon le réseau de voirie et les accès réels",
     "unexplored": false
    },
    {
     "to": "Parc de Fizi",
     "distance": "liaison locale à déterminer selon le réseau de voirie et les accès réels",
     "unexplored": false
    }
   ]
  }
 ],
 "historyBeats": [
  "Des arrangements successifs entre administrations, propriétaires et prestataires ont laissé des documents de formats et de qualité variables ; l’accès à une archive ne garantit ni son exhaustivité ni sa valeur probante.",
  "Une réforme récente de la gestion des dossiers a déplacé certaines responsabilités sans nécessairement uniformiser les pratiques. Les personnes qui savent où se trouvent les pièces peuvent être aussi importantes que les règles écrites.",
  "Les réseaux discrets se sont développés autour de la protection de sources et de documents sensibles. Leur histoire leur donne des contacts, mais aussi des rivalités et des obligations de discrétion."
 ],
 "improvisationHooks": [
  "Un registre présente une lacune explicable par plusieurs causes ordinaires : transfert administratif, erreur de saisie, destruction régulière ou intervention intéressée. La piste doit être testée par des sources indépendantes.",
  "Deux témoins décrivent le même échange avec des détails incompatibles ; vérifier leurs positions, leurs horaires, leurs relations et les traces disponibles avant de conclure à un mensonge.",
  "Une demande d’accès est recevable sur le fond mais retardée par une question de compétence entre services. Les personnages peuvent chercher le bon interlocuteur, documenter le retard ou en contester la légalité.",
  "Un intermédiaire propose un raccourci vers une pièce utile, au prix d’une faveur, d’une fuite ou d’une rupture de confiance ; l’offre n’assure ni l’authenticité ni l’admissibilité du document.",
  "Une décision prise au Parc de Fizi ou près du Bassin de Fizi produit des effets inattendus dans la Cité de Fizi. Établir d’abord les liens matériels et sociaux plutôt que supposer une connexion directe.",
  "Le messager blessé peut montrer sa preuve au groupe, la remettre à une personne présente ou la garder jusqu’à obtenir une garantie. Chaque option modifie qui la voit et qui peut la contester.",
  "La preuve indique un accès praticable sans établir à elle seule où il mène ni combien de temps il restera ouvert. Le groupe peut la comparer à une carte, interroger le messager ou chercher un autre té",
  "Une personne présente réclame que l’information soit partagée avant toute décision ; une autre veut d’abord protéger le messager. Les personnages doivent choisir qui contacter et quelles informations ",
  "Un intermédiaire propose d’aider à vérifier un détail de la preuve, mais demande à savoir qui accompagnera le groupe. Son aide peut accélérer la vérification tout en exposant le projet.",
  "Le groupe peut préparer une tentative vers le passage, obtenir davantage de renseignements sur place ou rendre l’existence de la preuve publique. Aucune voie ne garantit à elle seule la sécurité, le s"
 ],
 "contradictionsToWatch": [
  "Ne pas déduire du mot « bassin » la présence d’un lac, d’un cours d’eau, d’une retenue ou d’un bassin versant ; la géographie reste à établir.",
  "Ne pas déduire du mot « parc » un statut public, une végétation particulière, des équipements ou des horaires ; ces faits nécessitent une décision ultérieure.",
  "Ne pas confondre « Cité de Fizi » avec un type précis d’habitat, une population donnée ou une limite administrative connue.",
  "Ne pas transformer la discrétion des ordres cachés en omniscience ou en contrôle des institutions ; leurs actions laissent des risques, des coûts et des traces.",
  "Ne pas faire d’une coïncidence récurrente la solution aux problèmes d’enquête : les révélations doivent découler de démarches, de témoignages et de preuves vérifiables."
 ],
 "provider": "openai",
 "model": "gpt-6-luna",
 "critiqueSummary": "La proposition est prudente et bien alignée sur un cadre moderne, réaliste et sans surnaturel, mais elle est trop générique pour être lancée telle quelle. Elle protège correctement les faits encore inconnus — notamment la géographie des lieux — et propose des tensions institutionnelles crédibles. En revanche, plusieurs factions, éléments d’histoire et accroches introduisent déjà des structures et des antécédents non établis, tandis que les liens avec le messager blessé, le passage oublié et l’objectif de premier contact restent faibles. Pour le lancement, conserver ces principes, présenter les acteurs comme des pistes à valider plutôt que des faits acquis, et ancrer les accroches dans des choix concrets d’accès, de preuve et de confiance au Bassin de Fizi."
}
```

### providerCreativeCritique

```json
{
 "version": "provider_creative_critique_v1",
 "subject": "world_foundry",
 "revisedSummary": "La proposition est prudente et bien alignée sur un cadre moderne, réaliste et sans surnaturel, mais elle est trop générique pour être lancée telle quelle. Elle protège correctement les faits encore inconnus — notamment la géographie des lieux — et propose des tensions institutionnelles crédibles. En revanche, plusieurs factions, éléments d’histoire et accroches introduisent déjà des structures et des antécédents non établis, tandis que les liens avec le messager blessé, le passage oublié et l’objectif de premier contact restent faibles. Pour le lancement, conserver ces principes, présenter les acteurs comme des pistes à valider plutôt que des faits acquis, et ancrer les accroches dans des choix concrets d’accès, de preuve et de confiance au Bassin de Fizi.",
 "strengths": [
  "Les piliers rendent les limites institutionnelles, matérielles et juridiques faciles à traduire en jeu.",
  "Les invariants empêchent explicitement d’inventer la géographie ou l’infrastructure à partir des seuls noms des lieux.",
  "Les groupes sont décrits comme des acteurs humains aux moyens limités, sans pouvoir omnipotent ni explication surnaturelle.",
  "Les enjeux de provenance, de corroboration et de divulgation conviennent à une enquête où les informations peuvent être contestées."
 ],
 "risks": [
  "Les factions nommées, leur mandat et leurs réseaux constituent des faits de monde inventés, non confirmés par le contexte accepté ; le Cercle des Veilleurs du Registre, en particulier, risque de deven",
  "Les jalons historiques affirment des arrangements passés, une réforme récente et l’existence de réseaux établis sans ancrage fourni. Ils peuvent préempter la révélation lente et détourner la vérité dé",
  "La proposition décrit les lieux avec prudence, mais ne donne presque aucun point d’appui jouable au Bassin de Fizi : le messager, sa preuve, les personnes présentes et la décision immédiate ne sont pa",
  "Les formulations sur la compétence juridique et les demandes d’accès risquent de faire supposer un cadre administratif précis qui n’a pas encore été établi.",
  "Les accroches de registre, de réforme et de témoins incompatibles peuvent faire converger trop tôt l’enquête vers des archives et des institutions, au détriment des voies déjà prévues : carte, surviva",
  "Le champ fourni est tronqué ; l’ensemble des accroches et leur cohérence ne peuvent donc pas être évalués."
 ],
 "revisedHooks": [
  "Le messager blessé peut montrer sa preuve au groupe, la remettre à une personne présente ou la garder jusqu’à obtenir une garantie. Chaque option modifie qui la voit et qui peut la contester.",
  "La preuve indique un accès praticable sans établir à elle seule où il mène ni combien de temps il restera ouvert. Le groupe peut la comparer à une carte, interroger le messager ou chercher un autre té",
  "Une personne présente réclame que l’information soit partagée avant toute décision ; une autre veut d’abord protéger le messager. Les personnages doivent choisir qui contacter et quelles informations ",
  "Un intermédiaire propose d’aider à vérifier un détail de la preuve, mais demande à savoir qui accompagnera le groupe. Son aide peut accélérer la vérification tout en exposant le projet.",
  "Le groupe peut préparer une tentative vers le passage, obtenir davantage de renseignements sur place ou rendre l’existence de la preuve publique. Aucune voie ne garantit à elle seule la sécurité, le s"
 ],
 "keepInvariants": [
  "Le contexte reste moderne, réaliste et sans magie ni cause surnaturelle.",
  "Ne déduire aucune caractéristique physique, infrastructure ou distance réelle des noms Bassin de Fizi, Parc de Fizi et Cité de Fizi.",
  "Traiter les institutions et groupes comme des acteurs humains aux procédures, ressources, intérêts et limites plausibles.",
  "Ne pas confondre accusation, témoignage et preuve corroborée ; la provenance et les risques de divulgation comptent.",
  "Préserver la révélation lente et les pistes établies : carte, survivant et site.",
  "Ne pas remplacer ni dévoiler prématurément la vérité préparée concernant le Collectif de Dru, la route et l’obligation ancienne.",
  "Laisser aux personnages le choix de leurs interlocuteurs, de leur niveau de divulgation et de la suite à donner au premier contact."
 ],
 "provider": "openai",
 "model": "gpt-6-luna"
}
```


## Session `f426a5ef` (stage lot74) — La ville de Gral

### providerWorldFoundry

```json
{
 "version": "provider_world_foundry_v1",
 "pillars": [
  "Gral se comprend par ses institutions ordinaires : les permis, les archives, les budgets municipaux et les réputations ouvrent ou ferment des portes sans jamais abolir les contraintes du droit.",
  "Les ordres discrets sont des réseaux humains, pas des puissances surnaturelles. Leur secret repose sur la confiance, les intérêts, la compartimentation et le coût social d’une divulgation.",
  "L’héroïsme consiste surtout à obtenir des preuves fiables, à protéger les personnes exposées et à tenir ses engagements quand les procédures et les intérêts s’y opposent."
 ],
 "invariants": [
  "Le monde est contemporain et réaliste : aucune magie ni cause surnaturelle n’explique les événements.",
  "Les choix précisent des lieux nommés Bassin de Fizi, Parc de Fizi et Cité de Fizi, mais n’établissent pas à eux seuls leur position exacte, leur relief, leur climat ou leur hydrologie. Ces caractéristiques restent à définir avant d’être traitées comme des faits.",
  "Les institutions disposent de moyens, de compétences et de délais limités. Une administration peut être lente, divisée ou faillible, mais elle n’est ni omnisciente ni toute-puissante.",
  "Les preuves ont une provenance et une chaîne de conservation contestables ou vérifiables. Une rumeur, une image isolée ou une coïncidence ne constitue pas automatiquement une preuve décisive.",
  "Les habitants ont des raisons diverses de coopérer ou de se taire : sécurité, emploi, liens familiaux, réputation et méfiance envers les autorités.",
  "Aucun personnage joueur, incident initial ni fait criminel précis n’est établi par cette proposition."
 ],
 "factions": [
  {
   "name": "Cellule de liaison du Bassin",
   "agenda": "Entretenir un réseau discret de personnes capables de signaler des problèmes locaux et de mettre en relation témoins, associations et interlocuteurs institutionnels.",
   "pressure": "La cellule n’a ni mandat légal ni budget assuré. Ses membres doivent protéger leurs sources sans transformer la discrétion en obstacle à la vérification."
  },
  {
   "name": "Comité de gestion du Parc de Fizi",
   "agenda": "Préserver l’accès public au parc, coordonner son entretien et défendre les intérêts de ses usagers auprès des services responsables.",
   "pressure": "Les demandes d’entretien, les restrictions temporaires et les usages concurrents peuvent susciter des désaccords. Le comité dépend de décisions et de financements qu’il ne contrôle pas entièrement."
  },
  {
   "name": "Réseau des riverains de la Cité",
   "agenda": "Faire remonter les problèmes de voisinage et de services, et obtenir des réponses documentées des interlocuteurs compétents.",
   "pressure": "Les membres ne s’accordent pas toujours sur la publicité à donner à une affaire. Certains craignent les représailles ou la perte d’une relation utile; d’autres exigent des traces écrites."
  },
  {
   "name": "Bureau municipal des autorisations et archives",
   "agenda": "Appliquer les procédures locales, conserver les dossiers relevant de son mandat et justifier ses décisions.",
   "pressure": "Charge de travail, règles de divulgation et responsabilités réparties entre services ralentissent les demandes. Les agents protègent aussi la crédibilité de leur bureau et peuvent contester des sollicitations imprécises."
  }
 ],
 "geography": [
  {
   "name": "Bassin de Fizi",
   "pressure": "Lieu de contact choisi pour le lancement, mais dont la nature géographique exacte n’est pas établie. Avant toute scène qui dépend de l’eau, du relief ou de l’accès, préciser s’il s’agit d’un bassin topographique, d’un aménagement ou d’un nom de quartier.",
   "physicalEnvironment": "Établir sur place les accès, les constructions et les caractéristiques physiques pertinentes; le nom seul ne confirme ni plan d’eau ni cours d’eau.",
   "hydrology": {
    "present": false
   },
   "economyInputs": []
  },
  {
   "name": "Parc de Fizi",
   "pressure": "Espace de rencontre et d’usage public proposé. Les règles d’accès, l’entretien, la surveillance et les limites du parc restent des faits à fixer plutôt qu’à déduire de son nom.",
   "physicalEnvironment": "Parc nommé, sans description physique confirmée.",
   "economyInputs": [],
   "routes": [
    {
     "to": "Cité de Fizi",
     "distance": "à établir",
     "unexplored": false
    }
   ]
  },
  {
   "name": "Cité de Fizi",
   "pressure": "Lieu habité nommé, où les relations de voisinage et l’accès aux services peuvent compter dans une enquête. Sa forme urbaine, sa population et ses infrastructures ne sont pas encore établies.",
   "physicalEnvironment": "Lieu nommé; densité, bâtiments, services et voies restent à préciser.",
   "economyInputs": [],
   "routes": [
    {
     "to": "Bassin de Fizi",
     "distance": "à établir",
     "unexplored": false
    }
   ]
  }
 ],
 "historyBeats": [
  "La ville de Gral est le cadre retenu, mais aucune chronologie locale n’est encore fixée. Les récits de fondation, les limites administratives et les changements de nom devront être établis avant de servir de preuves ou de causes.",
  "La Cellule de liaison du Bassin s’est constituée comme proposition de réseau civique informel, non comme institution historique déjà attestée. Son ancienneté, ses membres et ses précédentes affaires restent à décider."
 ],
 "improvisationHooks": [
  "Un dossier existe, mais il est conservé par le service compétent sous une appellation inattendue; une demande précise et traçable peut être plus utile qu’une confrontation.",
  "Deux témoins décrivent sincèrement le même échange avec des détails incompatibles; vérifier leurs horaires, leurs accès et leurs sources avant de conclure à un mensonge.",
  "Un membre d’un réseau discret accepte d’aider à condition que son nom ne circule pas au-delà d’un interlocuteur défini.",
  "Une demande publique de documents protège la transparence mais risque d’identifier indirectement une personne que le groupe souhaitait préserver.",
  "Un organisme peut confirmer qu’une procédure a été suivie sans pouvoir confirmer que son résultat était juste ou complet.",
  "Le messager blessé montre une preuve du passage et demande que son nom ne soit transmis qu’à une personne de confiance.",
  "Une personne présente veut vérifier la preuve avant tout déplacement; le messager peut expliquer ce qu’il a vu, mais pas garantir qui d’autre connaît l’accès.",
  "Une demande d’aide institutionnelle pourrait protéger le groupe ou laisser une trace qui alertera un rival.",
  "Le groupe peut comparer la preuve, interroger le messager ou chercher un accès possible; chaque option apporte une certitude différente et expose à un coût différent.",
  "Un interlocuteur propose de conduire le groupe vers une piste, mais ne précise pas encore ce qu’il attend en échange."
 ],
 "contradictionsToWatch": [
  "Ne pas transformer le mot « bassin » en plan d’eau, bassin versant ou infrastructure hydraulique sans décision explicite.",
  "Ne pas inventer relief, climat, distances, temps de trajet, population ou ressources locales à partir des noms des lieux.",
  "Ne pas présenter un ordre discret comme une organisation omnipotente : ses membres ont des intérêts divergents, des traces administratives et une exposition réelle aux conséquences.",
  "Ne pas faire d’un secret institutionnel une preuve de faute; distinguer confidentialité légale, prudence personnelle, mauvaise gestion et dissimulation délibérée.",
  "Ne pas laisser une coïncidence résoudre à répétition une enquête; privilégier les recoupements, l’accès aux témoins et les limites concrètes des procédures."
 ],
 "provider": "openai",
 "model": "gpt-6-luna",
 "critiqueSummary": "Proposition cohérente avec un cadre moderne, réaliste et sans surnaturel, mais pas encore prête à être lancée telle quelle. Elle protège bien les faits non établis et propose des institutions plausibles; toutefois, elle ne reprend pas l’incident déclencheur déjà fixé par la campagne — un messager blessé et la preuve qu’un passage oublié sous le Quartier de Fizi est de nouveau praticable. Plusieurs factions et lieux ajoutés risquent aussi de brouiller les acteurs et les enjeux déjà établis. Pour le lancement, conserver les contraintes de réalisme, présenter ces ajouts comme des options plutôt que comme des faits, et ancrer la scène dans la rencontre avec le messager sans décréter la géographie encore inconnue."
}
```

### providerCreativeCritique

```json
{
 "version": "provider_creative_critique_v1",
 "subject": "world_foundry",
 "revisedSummary": "Proposition cohérente avec un cadre moderne, réaliste et sans surnaturel, mais pas encore prête à être lancée telle quelle. Elle protège bien les faits non établis et propose des institutions plausibles; toutefois, elle ne reprend pas l’incident déclencheur déjà fixé par la campagne — un messager blessé et la preuve qu’un passage oublié sous le Quartier de Fizi est de nouveau praticable. Plusieurs factions et lieux ajoutés risquent aussi de brouiller les acteurs et les enjeux déjà établis. Pour le lancement, conserver les contraintes de réalisme, présenter ces ajouts comme des options plutôt que comme des faits, et ancrer la scène dans la rencontre avec le messager sans décréter la géographie encore inconnue.",
 "strengths": [
  "Les institutions ont des mandats, des limites et des intérêts ordinaires, sans omniscience ni pouvoir arbitraire.",
  "Les ordres discrets sont présentés comme des réseaux humains fondés sur la confiance et la compartimentation, en accord avec le cadre établi.",
  "La provenance des preuves, la protection des témoins et les conséquences de la divulgation donnent de bons leviers d’enquête et de tension.",
  "La proposition évite à juste titre de déduire du seul nom des lieux leur relief, leur hydrologie ou leur infrastructure.",
  "Les accroches favorisent des pistes de vérification et des choix de divulgation plutôt que des conclusions automatiques."
 ],
 "risks": [
  "L’incident d’ouverture établi par la campagne est absent : le messager blessé, sa preuve et le passage oublié doivent rester au centre du premier contact.",
  "La Cellule de liaison, le Comité de gestion, le Réseau des riverains et le Bureau municipal sont des ajouts non confirmés; les présenter comme existants peut créer des faits de monde prématurés.",
  "L’ajout d’acteurs et de lieux potentiellement pertinents détourne l’attention du Collectif de Dru, de la route disputée et de l’objectif immédiat de décider ensemble de la suite.",
  "La prudence géographique est utile en préparation, mais répétée comme avertissement dans chaque description, elle peut rendre l’ouverture abstraite et sans prise jouable.",
  "L’idée que le passage est « sous le Quartier de Fizi » est un fait du scénario à préserver; elle ne doit pas être confondue avec une confirmation de tunnels, d’accès précis ou de conditions physiques "
 ],
 "revisedHooks": [
  "Le messager blessé montre une preuve du passage et demande que son nom ne soit transmis qu’à une personne de confiance.",
  "Une personne présente veut vérifier la preuve avant tout déplacement; le messager peut expliquer ce qu’il a vu, mais pas garantir qui d’autre connaît l’accès.",
  "Une demande d’aide institutionnelle pourrait protéger le groupe ou laisser une trace qui alertera un rival.",
  "Le groupe peut comparer la preuve, interroger le messager ou chercher un accès possible; chaque option apporte une certitude différente et expose à un coût différent.",
  "Un interlocuteur propose de conduire le groupe vers une piste, mais ne précise pas encore ce qu’il attend en échange."
 ],
 "keepInvariants": [
  "Cadre contemporain, réaliste et héroïque; aucune magie ni cause surnaturelle.",
  "Les institutions et les réseaux discrets restent humains, limités par leurs mandats, leurs moyens et leurs réputations.",
  "Le messager blessé et la preuve du passage oublié praticable sous le Quartier de Fizi restent l’accroche de campagne.",
  "La richesse visible du Quartier de Fizi est un leurre; la valeur réelle de la route et l’obligation ancienne demeurent des révélations à faire progressivement.",
  "Ne pas inventer la géographie, l’hydrologie, les accès ou les infrastructures des lieux à partir de leurs noms.",
  "Les nouveaux groupes et détails locaux restent des propositions à confirmer, pas des faits établis.",
  "Les personnages joueurs conservent le choix de la piste, du niveau de confidentialité et de la suite à donner."
 ],
 "provider": "openai",
 "model": "gpt-6-luna"
}
```


## Session `765be894` (stage lot74) — La ville de Gral

### providerWorldFoundry

```json
{
 "version": "provider_world_foundry_v1",
 "pillars": [
  "Les institutions ont des procédures, des budgets et une réputation à défendre; elles ne sont ni omnipotentes ni sans recours.",
  "Les déplacements, le droit, l’argent et les preuves imposent des limites concrètes aux personnes et aux organisations.",
  "Les secrets circulent par des réseaux humains et des choix délibérés, sans cause surnaturelle."
 ],
 "invariants": [
  "Le cadre est moderne: les lois, les transports, les communications et les rapports sociaux contemporains restent visibles.",
  "La magie n’existe pas; aucun phénomène surnaturel ne fournit d’explication ou de solution.",
  "Les organisations cachées sont des groupes humains aux moyens limités, exposés aux erreurs, aux conflits internes et aux conséquences légales.",
  "Une preuve peut être incomplète, contestée ou difficile à obtenir; les procédures et les témoins comptent.",
  "Les lieux nommés sont les seuls points de départ établis ici; leurs caractéristiques physiques non précisées restent à déterminer."
 ],
 "factions": [
  {
   "name": "Réseau des Veilleurs de Gral",
   "agenda": "Préserver des liens d’entraide entre habitants et garder certaines informations hors des mains de personnes susceptibles de les exploiter.",
   "pressure": "La discrétion protège ses membres, mais rend leurs décisions difficiles à vérifier et nourrit la méfiance. Le réseau ne contrôle ni les institutions ni l’information publique."
  },
  {
   "name": "Coordination civique de Fizi",
   "agenda": "Faire entendre les besoins des quartiers de Fizi auprès des services municipaux et obtenir des réponses vérifiables.",
   "pressure": "Ses membres dépendent du temps bénévole, de dossiers documentés et d’interlocuteurs qui changent; des désaccords internes peuvent ralentir une action commune."
  },
  {
   "name": "Bureau municipal des affaires de quartier",
   "agenda": "Traiter les demandes locales selon les compétences, budgets et délais qui lui sont attribués.",
   "pressure": "Un dossier incomplet ou hors compétence est renvoyé, tandis que la pression publique peut accélérer l’examen sans garantir la décision souhaitée."
  },
  {
   "name": "Consortium foncier de Gral",
   "agenda": "Sécuriser ses intérêts immobiliers et obtenir des décisions administratives et commerciales favorables à ses projets.",
   "pressure": "Il dispose d’avocats, de consultants et de moyens de communication, mais ses actes laissent des documents, des obligations contractuelles et des interlocuteurs susceptibles d’être contredits."
  }
 ],
 "geography": [
  {
   "name": "Bassin Fizi",
   "pressure": "Point de rencontre nommé, mais encore peu caractérisé. Les personnes qui s’y retrouvent doivent convenir d’un lieu précis, d’un horaire et d’un moyen de rester en contact; aucune infrastructure particulière n’est présumée.",
   "physicalEnvironment": "Caractéristiques physiques à établir; le nom seul ne confirme ni bassin hydrographique, ni plan d’eau, ni équipement.",
   "hydrology": {
    "present": false
   },
   "economyInputs": [],
   "routes": [
    {
     "to": "Quartier de Fizi Piest",
     "distance": "À établir selon l’implantation urbaine et le mode de déplacement.",
     "unexplored": false
    },
    {
     "to": "Cité de Fizi",
     "distance": "À établir selon l’implantation urbaine et le mode de déplacement.",
     "unexplored": false
    }
   ]
  },
  {
   "name": "Quartier de Fizi Piest",
   "pressure": "Le nom désigne un quartier, sans établir sa densité, ses services ou sa composition. Les enjeux locaux peuvent différer d’une rue à l’autre; les résidents, commerçants et services municipaux n’ont pas nécessairement les mêmes priorités.",
   "physicalEnvironment": "Environnement urbain contemporain; formes bâties, relief et conditions climatiques non établis.",
   "economyInputs": [],
   "routes": [
    {
     "to": "Bassin Fizi",
     "distance": "À établir selon l’implantation urbaine et le mode de déplacement.",
     "unexplored": false
    },
    {
     "to": "Cité de Fizi",
     "distance": "À établir selon l’implantation urbaine et le mode de déplacement.",
     "unexplored": false
    }
   ]
  },
  {
   "name": "Cité de Fizi",
   "pressure": "Lieu nommé dont les limites et la fonction précise restent à définir. Toute différence de statut, de services ou de conditions de vie avec le quartier voisin doit être établie par les faits, et non déduite du nom.",
   "physicalEnvironment": "Caractéristiques physiques à établir.",
   "economyInputs": [],
   "routes": [
    {
     "to": "Bassin Fizi",
     "distance": "À établir selon l’implantation urbaine et le mode de déplacement.",
     "unexplored": false
    },
    {
     "to": "Quartier de Fizi Piest",
     "distance": "À établir selon l’implantation urbaine et le mode de déplacement.",
     "unexplored": false
    }
   ]
  }
 ],
 "historyBeats": [
  "À une date encore à fixer, une décision municipale ou foncière controversée a fait naître des habitudes de mobilisation et des réseaux de confiance dans les secteurs de Fizi. Ses motifs, ses conséquences et les preuves disponibles restent à définir.",
  "Le Réseau des Veilleurs s’est formé en réponse à un besoin humain de protection et d’entraide; ses méthodes et sa réputation sont discutées, y compris parmi les habitants qu’il prétend servir."
 ],
 "improvisationHooks": [
  "Un document accessible par les voies ordinaires contient une incohérence vérifiable, mais son interprétation exige de retrouver sa source et sa date.",
  "Une personne bien informée accepte de parler seulement si sa sécurité, son emploi ou la confidentialité promise ne sont pas mis en péril.",
  "Deux services publics se renvoient une demande parce que leurs compétences se chevauchent; un dossier mieux étayé ou une démarche de recours peut faire avancer la situation.",
  "Un membre du réseau clandestin veut révéler une information, tandis qu’un autre craint de compromettre des personnes vulnérables.",
  "Une réunion publique, une consultation ou une échéance administrative crée une occasion d’agir, mais oblige à choisir entre rapidité, discrétion et transparence.",
  "Le messager peut montrer la preuve du passage, mais demande d’abord qui la verra et comment sa sécurité sera protégée.",
  "Un détail de la preuve permet de chercher sa source ou sa date par une démarche vérifiable; le faire publiquement peut attirer l’attention d’un rival.",
  "Le groupe peut suivre la piste du messager, examiner la preuve avant de bouger, ou demander l’aide d’une faction locale; chaque voie engage une confiance différente.",
  "Une personne liée à la coordination civique accepte de faciliter un contact, à condition que le groupe précise ce qu’il compte partager.",
  "Une démarche auprès d’un service compétent peut établir qui détient les documents utiles, mais les délais et le périmètre de compétence restent à vérifier."
 ],
 "contradictionsToWatch": [
  "Ne pas traiter le secret comme une preuve de culpabilité: la discrétion peut protéger une source, mais elle peut aussi soustraire un groupe à la responsabilité.",
  "Ne pas transformer les institutions en bloc unique: les agents ont des mandats, des contraintes et des marges de jugement distincts.",
  "Ne pas confondre influence et contrôle; les acteurs puissants peuvent peser sur une décision sans déterminer seuls son issue.",
  "Ne pas inventer de données géographiques, climatiques, hydrologiques, économiques ou démographiques à partir des noms des lieux.",
  "Les réseaux cachés peuvent produire des révélations, mais les faits doivent rester accessibles par des indices, des témoignages, des documents ou des démarches plausibles."
 ],
 "provider": "openai",
 "model": "gpt-6-luna",
 "critiqueSummary": "Proposition solide sur les limites du pouvoir institutionnel et la plausibilité moderne, mais pas encore prête à lancer : elle reste trop indéterminée pour cadrer une première scène et ne relie pas assez ses factions à l’objectif, au messager blessé ni à la route oubliée. Conserver les factions, les contraintes et les lieux comme éléments de préparation; préciser leur lien avec le conflit déjà établi, sans présenter comme faits acquis des caractéristiques physiques, historiques ou institutionnelles encore inconnues. À Bassin Fizi, laisser les joueurs choisir comment établir le contact et quelle piste suivre : examiner la preuve, parler au messager ou solliciter une faction. Leurs démarches doivent faire avancer l’enquête, avec des coûts possibles en temps, discrétion, confiance ou exposition plutôt qu’un blocage."
}
```

### providerCreativeCritique

```json
{
 "version": "provider_creative_critique_v1",
 "subject": "world_foundry",
 "revisedSummary": "Proposition solide sur les limites du pouvoir institutionnel et la plausibilité moderne, mais pas encore prête à lancer : elle reste trop indéterminée pour cadrer une première scène et ne relie pas assez ses factions à l’objectif, au messager blessé ni à la route oubliée. Conserver les factions, les contraintes et les lieux comme éléments de préparation; préciser leur lien avec le conflit déjà établi, sans présenter comme faits acquis des caractéristiques physiques, historiques ou institutionnelles encore inconnues. À Bassin Fizi, laisser les joueurs choisir comment établir le contact et quelle piste suivre : examiner la preuve, parler au messager ou solliciter une faction. Leurs démarches doivent faire avancer l’enquête, avec des coûts possibles en temps, discrétion, confiance ou exposition plutôt qu’un blocage.",
 "strengths": [
  "Les piliers et invariants maintiennent nettement le cadre moderne, réaliste et sans surnaturel.",
  "Les factions ont des intérêts et des limites distincts; elles ne sont pas décrites comme omnipotentes.",
  "La proposition évite de déduire la géographie ou les infrastructures du seul nom des lieux.",
  "Les pistes d’improvisation favorisent des preuves vérifiables, des témoins prudents et des frictions institutionnelles."
 ],
 "risks": [
  "Le texte traite les lieux comme presque entièrement indéterminés, alors que la scène et le scénario établissent déjà Bassin Fizi, Quartier de Fizi Piest, un messager blessé et un passage oublié redeve",
  "Les factions proposées ne sont pas clairement reliées aux acteurs et pressions déjà annoncés, notamment le Bureau de Zeillyaim et la Coalition de Diellvoal. Leur correspondance reste à établir; ne pas",
  "Les deux repères historiques restent vagues et risquent de créer du passé canonique sans utilité immédiate pour l’enquête.",
  "Les accroches sont surtout administratives ou générales; elles ne donnent pas encore de choix d’ouverture directement jouables autour de la preuve et du contact.",
  "La discrétion du réseau clandestin pourrait devenir un raccourci d’intrigue ou une culpabilité implicite; préserver l’ambiguïté et les responsabilités individuelles."
 ],
 "revisedHooks": [
  "Le messager peut montrer la preuve du passage, mais demande d’abord qui la verra et comment sa sécurité sera protégée.",
  "Un détail de la preuve permet de chercher sa source ou sa date par une démarche vérifiable; le faire publiquement peut attirer l’attention d’un rival.",
  "Le groupe peut suivre la piste du messager, examiner la preuve avant de bouger, ou demander l’aide d’une faction locale; chaque voie engage une confiance différente.",
  "Une personne liée à la coordination civique accepte de faciliter un contact, à condition que le groupe précise ce qu’il compte partager.",
  "Une démarche auprès d’un service compétent peut établir qui détient les documents utiles, mais les délais et le périmètre de compétence restent à vérifier."
 ],
 "keepInvariants": [
  "Cadre contemporain, technologie moderne et absence de magie ou de causes surnaturelles.",
  "Institutions et organisations humaines aux compétences, budgets, procédures, réputations et moyens limités.",
  "Les déplacements, le droit, l’argent, les communications et l’accès aux preuves imposent des contraintes concrètes.",
  "Les secrets peuvent protéger des personnes ou éviter la responsabilité; ils ne prouvent pas à eux seuls une culpabilité.",
  "Ne pas inventer de caractéristiques physiques, d’infrastructures, de distances ou d’histoire locale tant qu’elles ne sont pas établies.",
  "Garder accessibles les pistes centrales de l’enquête; les revers doivent coûter du temps, de la sécurité, de la discrétion ou de la confiance, pas supprimer toute voie d’avancement."
 ],
 "provider": "openai",
 "model": "gpt-6-luna"
}
```


## Session `f3a594b1` (stage lot74) — La ville de Gral

### providerWorldFoundry

```json
{
 "version": "provider_world_foundry_v1",
 "pillars": [
  "Les institutions de Gral ont des compétences définies, des procédures, des budgets et une réputation à défendre. Elles peuvent aider, ralentir ou contrecarrer une enquête, mais ne contrôlent pas tout.",
  "Les preuves doivent avoir une provenance vérifiable et peuvent être contestées, perdues ou mal interprétées. Les témoignages, documents et traces numériques ne se valent pas automatiquement.",
  "Le courage héroïque consiste souvent à protéger des personnes et à persévérer face aux pressions, plutôt qu’à recourir à la force."
 ],
 "invariants": [
  "Gral est une ville moderne soumise aux lois, aux transports, aux communications et aux contraintes sociales contemporaines.",
  "Aucune magie ni cause surnaturelle n’existe dans ce cadre. Les événements inexpliqués ont des causes humaines ou matérielles, même si elles restent à découvrir.",
  "Les ordres discrets sont des réseaux humains limités, avec des membres, des intérêts et des vulnérabilités; leur existence ne les soustrait pas aux conséquences ordinaires.",
  "Bassin Fizi, Quartier de Fizi Piest et Cité de Fizi sont des lieux de départ établis, mais leurs caractéristiques physiques précises restent à définir."
 ],
 "factions": [
  {
   "name": "Réseau des Veilleurs de Gral",
   "agenda": "Préserver l’influence de ses membres dans les affaires locales en contrôlant discrètement l’accès à certaines informations et relations.",
   "pressure": "Le réseau préfère les faveurs, les retards administratifs et la pression réputationnelle à l’affrontement ouvert. Ses membres n’ont ni couverture universelle ni loyauté garantie."
  },
  {
   "name": "Bureau municipal des affaires de quartier",
   "agenda": "Traiter les demandes des habitants et maintenir la confiance du public malgré des ressources limitées.",
   "pressure": "Les dossiers circulent selon des procédures et des priorités concurrentes; les agents peuvent être prudents, débordés ou soucieux de leur carrière."
  },
  {
   "name": "Collectif des riverains de Fizi",
   "agenda": "Obtenir des réponses et des décisions locales qui tiennent compte des besoins des habitants.",
   "pressure": "Ses membres ne partagent pas tous les mêmes intérêts. Une prise de position publique peut attirer l’attention, exposer des sources ou creuser des désaccords."
  }
 ],
 "geography": [
  {
   "name": "Bassin Fizi",
   "pressure": "Lieu de rencontre et d’échange dont la forme, les abords et les usages précis ne sont pas encore établis. Les contacts y dépendent de la confiance, de la disponibilité des personnes et de la discrétion souhaitée.",
   "economyInputs": [],
   "routes": [
    {
     "to": "Quartier de Fizi Piest",
     "distance": "trajet local à préciser",
     "unexplored": false
    },
    {
     "to": "Cité de Fizi",
     "distance": "trajet local à préciser",
     "unexplored": false
    }
   ]
  },
  {
   "name": "Quartier de Fizi Piest",
   "pressure": "Un secteur de la ville où les liens de voisinage et les réputations peuvent faciliter une démarche ou la rendre délicate. Aucune caractéristique bâtie ou physique particulière n’est fixée.",
   "economyInputs": [],
   "routes": [
    {
     "to": "Bassin Fizi",
     "distance": "trajet local à préciser",
     "unexplored": false
    },
    {
     "to": "Cité de Fizi",
     "distance": "trajet local à préciser",
     "unexplored": false
    }
   ]
  },
  {
   "name": "Cité de Fizi",
   "pressure": "Un lieu de vie associé à des enjeux de représentation et d’accès aux interlocuteurs. Les services, les bâtiments et les conditions matérielles devront être établis avant d’en tirer des conclusions pratiques.",
   "economyInputs": [],
   "routes": [
    {
     "to": "Bassin Fizi",
     "distance": "trajet local à préciser",
     "unexplored": false
    },
    {
     "to": "Quartier de Fizi Piest",
     "distance": "trajet local à préciser",
     "unexplored": false
    }
   ]
  }
 ],
 "historyBeats": [
  "Des décisions locales antérieures ont laissé des dossiers incomplets et des souvenirs divergents. Ces traces peuvent nourrir une enquête, mais aucune version ne doit être tenue pour vraie sans vérification.",
  "Les Veilleurs ont construit leur influence au fil de relations personnelles et d’échanges de services; leur histoire ne leur confère ni contrôle total de la ville ni immunité juridique."
 ],
 "improvisationHooks": [
  "Un premier contact peut proposer un fait vérifiable, une piste à confirmer ou une limite claire quant à ce qu’il accepte de partager.",
  "Une demande ordinaire peut révéler les frictions entre délais administratifs, protection de la vie privée et intérêt public.",
  "Une preuve utile peut soulever une question de provenance, de consentement ou de conservation avant de pouvoir être diffusée.",
  "Un membre d’un réseau discret peut coopérer pour ses propres raisons sans représenter l’ensemble du réseau.",
  "Le messager peut montrer la preuve de la route, mais demander que son identité reste hors des notes ou des échanges officiels.",
  "Les personnages peuvent examiner la carte avec lui : un détail précis est vérifiable, tandis qu’un autre exige de retrouver sa source.",
  "Un contact local peut proposer de conduire le groupe vers un accès au passage, sans garantir que la route sera encore praticable au retour.",
  "Le Réseau de Bis peut chercher à obtenir la preuve ou à retarder sa circulation; ses moyens et ses raisons restent à découvrir.",
  "Les personnages peuvent consulter un service municipal ou les riverains, au prix possible d’un délai, d’une trace administrative ou d’une exposition publique."
 ],
 "contradictionsToWatch": [
  "Ne pas transformer le secret des Veilleurs en omniscience, en pouvoir institutionnel absolu ou en preuve d’une conspiration générale.",
  "Ne pas déduire la topographie, le climat, l’hydrologie, les ressources ou les distances de Gral à partir du seul nom de ses lieux.",
  "Ne pas faire d’une coïncidence répétée un substitut à l’enquête, aux décisions des personnages ou aux limites des institutions.",
  "Ne pas confondre une rumeur plausible avec un fait établi ni une information obtenue avec une preuve recevable ou fiable."
 ],
 "provider": "openai",
 "model": "gpt-6-luna",
 "critiqueSummary": "Proposition solide sur les limites institutionnelles, la prudence envers les preuves et l’absence de surnaturel, mais pas encore prête au lancement : elle reste générique et ne relie pas ses factions à la pression immédiate du messager blessé ni à la route oubliée de Quartier de Fizi Piest. Remplacer les « Veilleurs de Gral » par le Réseau de Bis, acteur déjà établi dans la campagne, sans lui attribuer de toute-puissance ni fixer d’avance ses intentions précises. Garder les lieux et les trajets matériellement indéterminés tant qu’ils ne sont pas établis en jeu. Les premiers contacts devraient donner aux joueurs des choix concrets — vérifier la carte, parler au messager ou chercher un accès au site — avec des informations vérifiables et des coûts possibles, sans imposer une faction ni une méthode."
}
```

### providerCreativeCritique

```json
{
 "version": "provider_creative_critique_v1",
 "subject": "world_foundry",
 "revisedSummary": "Proposition solide sur les limites institutionnelles, la prudence envers les preuves et l’absence de surnaturel, mais pas encore prête au lancement : elle reste générique et ne relie pas ses factions à la pression immédiate du messager blessé ni à la route oubliée de Quartier de Fizi Piest. Remplacer les « Veilleurs de Gral » par le Réseau de Bis, acteur déjà établi dans la campagne, sans lui attribuer de toute-puissance ni fixer d’avance ses intentions précises. Garder les lieux et les trajets matériellement indéterminés tant qu’ils ne sont pas établis en jeu. Les premiers contacts devraient donner aux joueurs des choix concrets — vérifier la carte, parler au messager ou chercher un accès au site — avec des informations vérifiables et des coûts possibles, sans imposer une faction ni une méthode.",
 "strengths": [
  "Les institutions sont décrites comme limitées par leurs procédures, leurs ressources et leur réputation.",
  "La distinction entre témoignage, document, trace numérique et preuve vérifiable soutient une enquête crédible.",
  "Les invariants respectent le cadre moderne, réaliste et sans surnaturel, sans déduire la géographie des noms.",
  "Les propositions d’improvisation privilégient des pistes vérifiables, le consentement et les intérêts propres des interlocuteurs."
 ],
 "risks": [
  "Le Réseau des Veilleurs de Gral est une faction ajoutée qui concurrence le Réseau de Bis, déjà établi comme acteur moteur de la campagne.",
  "La proposition ne met pas en jeu l’accroche active : le messager blessé, la preuve du passage praticable et la route disputée.",
  "Les descriptions des trois lieux et de leurs liaisons restent si indéterminées qu’elles offrent peu de prises immédiates pour la scène.",
  "Le ton prudent peut devenir une liste de réserves plutôt qu’une situation jouable avec un interlocuteur, une piste et un enjeu de décision.",
  "Les références aux dossiers incomplets et à l’influence passée des Veilleurs introduisent une histoire non établie et risquent de brouiller la vérité de campagne."
 ],
 "revisedHooks": [
  "Le messager peut montrer la preuve de la route, mais demander que son identité reste hors des notes ou des échanges officiels.",
  "Les personnages peuvent examiner la carte avec lui : un détail précis est vérifiable, tandis qu’un autre exige de retrouver sa source.",
  "Un contact local peut proposer de conduire le groupe vers un accès au passage, sans garantir que la route sera encore praticable au retour.",
  "Le Réseau de Bis peut chercher à obtenir la preuve ou à retarder sa circulation; ses moyens et ses raisons restent à découvrir.",
  "Les personnages peuvent consulter un service municipal ou les riverains, au prix possible d’un délai, d’une trace administrative ou d’une exposition publique."
 ],
 "keepInvariants": [
  "Gral est une ville moderne régie par les contraintes ordinaires du droit, des transports, des communications, de l’argent et des relations sociales.",
  "Aucune magie ni cause surnaturelle n’existe dans ce cadre; les faits inexpliqués ont des causes humaines ou matérielles à découvrir.",
  "Les réseaux discrets restent des acteurs humains limités, vulnérables aux conséquences ordinaires et sans contrôle total sur les institutions ou la ville.",
  "Ne pas fixer la topographie, les bâtiments, le climat, les distances ou les conditions matérielles des lieux avant qu’ils soient établis.",
  "Ne pas présenter une rumeur comme un fait, ni confondre une information obtenue avec une preuve fiable ou recevable.",
  "Préserver l’accroche et les choix ouverts de la campagne sans imposer une faction, un itinéraire ou une décision aux personnages."
 ],
 "provider": "openai",
 "model": "gpt-6-luna"
}
```


## Session `314d008d` (stage lot74) — La ville de Gral

### providerWorldFoundry

```json
{
 "version": "provider_world_foundry_v1",
 "pillars": [
  "Les institutions de Gral suivent des procédures, dépendent de budgets et protègent leur réputation ; elles peuvent se tromper, résister ou être contraintes par des preuves.",
  "Les enquêtes s’appuient sur des témoignages, des documents et des observations que l’on peut vérifier, contester ou perdre.",
  "La confiance et l’accès se gagnent par des relations concrètes ; les moyens de transport, les horaires, le droit et l’argent limitent les choix."
 ],
 "invariants": [
  "Gral appartient au monde moderne : le droit, les technologies et les usages sociaux contemporains restent visibles.",
  "Aucun phénomène surnaturel ni magie n’explique les événements. Les organisations secrètes sont composées de personnes et agissent par des moyens ordinaires.",
  "Aucun fait physique n’est encore établi pour le Bassin Fizi, le Quartier de Fizi Piest ou la Cité de Fizi ; leurs noms ne suffisent pas à déterminer leur géographie.",
  "Les capacités et seuils des règles de jeu ne constituent pas des lois du monde."
 ],
 "factions": [
  {
   "name": "Services municipaux de Gral",
   "agenda": "Assurer les services publics tout en respectant les budgets, les compétences administratives et les obligations de transparence.",
   "pressure": "Les dossiers incomplets, les responsabilités partagées entre services et la crainte d’une mauvaise publicité peuvent ralentir une réponse sans la rendre impossible."
  },
  {
   "name": "Réseau des Maisons de Fizi",
   "agenda": "Préserver l’influence et l’entraide de familles, d’associations et de commerces liés aux lieux de Fizi, sans exposer leurs intérêts à des acteurs extérieurs.",
   "pressure": "Ses membres ne forment pas un bloc : les obligations de loyauté et les désaccords internes rendent l’accès aux informations inégal."
  },
  {
   "name": "Collectif des Veilleurs de Gral",
   "agenda": "Documenter des décisions locales et des réseaux d’influence discrets, puis faire circuler des informations jugées d’intérêt public.",
   "pressure": "La vérification coûte du temps et de l’argent ; publier une accusation mal étayée menace sa crédibilité et peut fermer des sources."
  }
 ],
 "geography": [
  {
   "name": "Bassin Fizi",
   "pressure": "Lieu de départ nommé, à préciser en jeu ou lors de la préparation suivante ; ne présume ni d’un bassin hydrographique ni d’un plan d’eau.",
   "routes": [
    {
     "to": "Quartier de Fizi Piest",
     "distance": "à établir",
     "unexplored": false
    },
    {
     "to": "Cité de Fizi",
     "distance": "à établir",
     "unexplored": false
    }
   ],
   "economyInputs": []
  },
  {
   "name": "Quartier de Fizi Piest",
   "pressure": "Lieu de départ nommé ; son bâti, ses services, ses voies d’accès et ses usages restent à établir.",
   "routes": [
    {
     "to": "Bassin Fizi",
     "distance": "à établir",
     "unexplored": false
    },
    {
     "to": "Cité de Fizi",
     "distance": "à établir",
     "unexplored": false
    }
   ],
   "economyInputs": []
  },
  {
   "name": "Cité de Fizi",
   "pressure": "Lieu de départ nommé ; ne pas présumer qu’il s’agit d’un ensemble résidentiel, d’un centre civique ou d’un site isolé avant confirmation.",
   "routes": [
    {
     "to": "Bassin Fizi",
     "distance": "à établir",
     "unexplored": false
    },
    {
     "to": "Quartier de Fizi Piest",
     "distance": "à établir",
     "unexplored": false
    }
   ],
   "economyInputs": []
  }
 ],
 "historyBeats": [
  "Aucun événement historique local n’est établi à ce stade. Une fois documenté, le passé de Gral doit influer sur des enjeux présents — propriété, réputation, accès aux archives ou confiance envers les institutions — plutôt que servir de décor interchangeable."
 ],
 "improvisationHooks": [
  "Un registre, une décision administrative ou une version archivée peut éclairer un désaccord, sans constituer automatiquement une preuve décisive.",
  "Une organisation discrète peut exister derrière une activité légale ordinaire ; ses membres, ses méthodes et ses limites restent humains et vérifiables.",
  "Les détails physiques et les trajets des trois lieux restent ouverts : les fixer seulement lorsque la préparation ou la table les établit, puis maintenir cette continuité.",
  "Le messager blessé peut montrer la preuve du passage, mais demande d’abord qui, parmi les personnes présentes, prendra la responsabilité de la garder.",
  "Une personne liée au Réseau de Bis cherche à obtenir la preuve ou à retarder sa circulation ; son identité et ses moyens restent à établir en scène.",
  "Le groupe peut vérifier la preuve, interroger le messager, chercher un contact local ou rendre l’information publique avant qu’elle soit étouffée.",
  "Avant de partir, convenez ensemble de la priorité : atteindre le passage, sécuriser le témoignage ou négocier un accès. La route exacte reste à déterminer.",
  "Une démarche auprès d’un service municipal ou d’un relais local peut aider, mais les délais, les compétences et les risques de réputation limitent ce qu’il peut promettre."
 ],
 "contradictionsToWatch": [
  "Ne pas convertir les noms Bassin Fizi, Quartier de Fizi Piest ou Cité de Fizi en faits géographiques non confirmés.",
  "Ne pas confondre secret organisationnel et causalité surnaturelle ; toute révélation doit avoir un mécanisme humain plausible.",
  "Ne pas faire des institutions des autorités omniscientes ou omnipotentes : leurs compétences, leurs ressources et leurs procédures doivent limiter leur action.",
  "Ne pas résoudre régulièrement les enquêtes par coïncidence, révélation providentielle ou preuve irréfutable apparue sans chaîne d’accès crédible."
 ],
 "provider": "openai",
 "model": "gpt-6-luna",
 "critiqueSummary": "Proposition cohérente avec le cadre moderne, réaliste et sans surnaturel, mais trop prudente pour être prête à lancer : elle protège bien les faits encore inconnus, au prix d’une pression immédiate et de prises concrètes trop faibles. Conserver ces garde-fous, mais ancrer l’ouverture dans les faits déjà établis par la campagne : un messager blessé détient la preuve qu’un passage oublié sous Quartier de Fizi Piest est de nouveau praticable ; le Réseau de Bis veut garder la main sur la situation ; l’accès au site et le retour peuvent devenir plus coûteux. Laisser la géographie précise, les distances et les moyens d’accès indéterminés tant que la préparation ou la table ne les fixe pas. Les factions proposées peuvent rester des options de pression institutionnelle ou civique, sans remplacer ni définir le Réseau de Bis."
}
```

### providerCreativeCritique

```json
{
 "version": "provider_creative_critique_v1",
 "subject": "world_foundry",
 "revisedSummary": "Proposition cohérente avec le cadre moderne, réaliste et sans surnaturel, mais trop prudente pour être prête à lancer : elle protège bien les faits encore inconnus, au prix d’une pression immédiate et de prises concrètes trop faibles. Conserver ces garde-fous, mais ancrer l’ouverture dans les faits déjà établis par la campagne : un messager blessé détient la preuve qu’un passage oublié sous Quartier de Fizi Piest est de nouveau praticable ; le Réseau de Bis veut garder la main sur la situation ; l’accès au site et le retour peuvent devenir plus coûteux. Laisser la géographie précise, les distances et les moyens d’accès indéterminés tant que la préparation ou la table ne les fixe pas. Les factions proposées peuvent rester des options de pression institutionnelle ou civique, sans remplacer ni définir le Réseau de Bis.",
 "strengths": [
  "Les institutions ont des compétences, des budgets et une réputation à protéger, sans devenir omnipotentes.",
  "Les preuves peuvent être vérifiées ou contestées ; l’enquête ne dépend pas d’une révélation miraculeuse.",
  "Les invariants distinguent clairement le secret humain du surnaturel et empêchent d’inférer une géographie à partir des noms.",
  "Les factions proposées ont des intérêts et des limites plausibles dans un cadre contemporain."
 ],
 "risks": [
  "L’ouverture manque de tension jouable : le messager blessé, sa preuve et le rival déjà actif, pourtant établis dans le cadre de campagne, n’apparaissent pas dans les accroches.",
  "La proposition laisse l’objectif de premier contact sans interlocuteur présent ni décision concrète à prendre.",
  "Les trois factions ajoutées peuvent détourner l’attention du Réseau de Bis et du conflit prévu si leur rôle n’est pas explicitement secondaire et optionnel.",
  "Des routes réciproques entre les lieux suggèrent une structure de déplacement avant que leur existence ou leur configuration soit établie.",
  "La prudence répétée sur les lieux risque de produire une préparation abstraite plutôt qu’une scène immédiatement jouable."
 ],
 "revisedHooks": [
  "Le messager blessé peut montrer la preuve du passage, mais demande d’abord qui, parmi les personnes présentes, prendra la responsabilité de la garder.",
  "Une personne liée au Réseau de Bis cherche à obtenir la preuve ou à retarder sa circulation ; son identité et ses moyens restent à établir en scène.",
  "Le groupe peut vérifier la preuve, interroger le messager, chercher un contact local ou rendre l’information publique avant qu’elle soit étouffée.",
  "Avant de partir, convenez ensemble de la priorité : atteindre le passage, sécuriser le témoignage ou négocier un accès. La route exacte reste à déterminer.",
  "Une démarche auprès d’un service municipal ou d’un relais local peut aider, mais les délais, les compétences et les risques de réputation limitent ce qu’il peut promettre."
 ],
 "keepInvariants": [
  "Gral est moderne et réaliste ; aucune magie ni cause surnaturelle ne doit expliquer les événements.",
  "Les organisations secrètes sont composées de personnes et agissent par des moyens humains vérifiables.",
  "Ne pas déduire la géographie, le bâti, les distances ou les voies d’accès des noms Bassin Fizi, Quartier de Fizi Piest et Cité de Fizi.",
  "Les institutions restent contraintes par leurs procédures, leurs compétences, leurs ressources et leur réputation.",
  "Les témoignages et documents peuvent être contestés ; toute preuve importante doit avoir une chaîne d’accès crédible.",
  "Le Réseau de Bis et le passage oublié restent des éléments établis du cadre de campagne ; les factions proposées ne les remplacent pas.",
  "Les règles et seuils acceptés ne deviennent pas des lois du monde et ne doivent pas être modifiés."
 ],
 "provider": "openai",
 "model": "gpt-6-luna"
}
```


## Session `0a258f9a` (stage lot74) — La ville de Gral

### providerWorldFoundry

```json
{
 "version": "provider_world_foundry_v1",
 "pillars": [
  "Les institutions de Gral ont des procédures, des budgets limités et une réputation à défendre ; elles peuvent agir, mais aussi se tromper, tarder ou refuser de coopérer.",
  "Les réseaux d’entraide et les associations locales rendent l’action collective possible, sans effacer les désaccords ni les coûts personnels.",
  "Les groupes cachés restent humains et faillibles. Leur influence passe par des relations et des intérêts identifiables, non par des moyens surnaturels."
 ],
 "invariants": [
  "Le cadre est moderne, réaliste et dépourvu de magie ou de causes surnaturelles.",
  "La loi, les preuves, les transports, l’argent et l’accès aux dossiers imposent des limites concrètes aux personnages et aux institutions.",
  "La confidentialité n’est jamais absolue : une information peut laisser des traces, être contestée ou parvenir à des personnes non prévues.",
  "Le Bassin Fizi, le Quartier de Fizi Piest et la Cité de Fizi sont des lieux de départ établis ; leurs caractéristiques physiques précises ne sont pas fixées ici."
 ],
 "factions": [
  {
   "name": "Collectif de veille de Fizi",
   "agenda": "Aider les habitants à documenter les problèmes de quartier et à obtenir des réponses des services concernés.",
   "pressure": "Ses membres ont peu de temps et de moyens ; publier une accusation mal vérifiée pourrait nuire à des voisins autant qu’à sa crédibilité."
  },
  {
   "name": "Cellule de coordination municipale",
   "agenda": "Gérer les demandes interservices et prévenir les crises de réputation ou les interruptions de service.",
   "pressure": "Les dossiers circulent entre services aux priorités différentes ; les responsables sont soumis à des délais, à des règles de confidentialité et à une surveillance politique."
  },
  {
   "name": "Le Cercle des Quais",
   "agenda": "Préserver l’influence de ses membres sur les décisions touchant leurs intérêts dans le bassin Fizi, tout en limitant l’attention publique.",
   "pressure": "Sa discrétion dépend de relations ordinaires et d’intermédiaires. Une fuite, une promesse non tenue ou une preuve vérifiable peut provoquer des rivalités internes et attirer l’examen institutionnel."
  }
 ],
 "geography": [
  {
   "name": "Bassin Fizi",
   "pressure": "Lieu de rencontre et de circulation entre les quartiers. Les horaires, les accès et les responsabilités administratives peuvent compliquer un rendez-vous ou une vérification ; aucune caractéristique hydrologique n’est établie.",
   "physicalEnvironment": "Espace urbain contemporain ; forme précise et présence d’eau non établies.",
   "hydrology": {
    "present": false
   },
   "economyInputs": [],
   "crossingInfrastructure": {
    "existence": "absent"
   },
   "routes": [
    {
     "to": "Quartier de Fizi Piest",
     "distance": "trajet urbain, durée et mode à établir en jeu",
     "unexplored": false
    },
    {
     "to": "Cité de Fizi",
     "distance": "trajet urbain, durée et mode à établir en jeu",
     "unexplored": false
    }
   ]
  },
  {
   "name": "Quartier de Fizi Piest",
   "pressure": "Les liens de voisinage facilitent les introductions, mais les habitants ne partagent pas tous les mêmes intérêts ; la demande de discrétion peut entrer en conflit avec le besoin de témoins.",
   "physicalEnvironment": "Quartier urbain contemporain ; relief, climat et équipements précis non établis.",
   "hydrology": {
    "present": false
   },
   "economyInputs": [],
   "routes": [
    {
     "to": "Bassin Fizi",
     "distance": "trajet urbain, durée et mode à établir en jeu",
     "unexplored": false
    },
    {
     "to": "Cité de Fizi",
     "distance": "trajet urbain, durée et mode à établir en jeu",
     "unexplored": false
    }
   ]
  },
  {
   "name": "Cité de Fizi",
   "pressure": "La concentration de résidents et d’activités crée des occasions de coopération comme des frictions autour du bruit, de l’entretien et de l’accès aux services. Les règles de résidence et les interlocuteurs compétents sont à vérifier au cas par cas.",
   "physicalEnvironment": "Ensemble urbain contemporain ; statut architectural et équipements précis non établis.",
   "hydrology": {
    "present": false
   },
   "economyInputs": [],
   "routes": [
    {
     "to": "Bassin Fizi",
     "distance": "trajet urbain, durée et mode à établir en jeu",
     "unexplored": false
    },
    {
     "to": "Quartier de Fizi Piest",
     "distance": "trajet urbain, durée et mode à établir en jeu",
     "unexplored": false
    }
   ]
  }
 ],
 "historyBeats": [
  "La création du Collectif de veille de Fizi a suivi plusieurs demandes de quartier restées sans réponse claire. Il a appris à conserver des copies et à distinguer témoignage, rumeur et pièce vérifiable.",
  "Le Cercle des Quais s’est constitué autour de relations d’affaires et d’accès aux décideurs locaux ; son nom est connu de quelques personnes, mais sa composition et son degré de coordination restent incertains.",
  "La cellule municipale a récemment centralisé une partie du suivi des demandes. Cette réorganisation promet une meilleure traçabilité, mais les anciens dossiers et les nouvelles procédures ne s’emboîtent pas toujours."
 ],
 "improvisationHooks": [
  "Une demande officielle reçoit une réponse partielle qui révèle une différence entre la procédure écrite et la pratique d’un service.",
  "Deux témoins décrivent le même événement depuis des positions différentes ; leurs versions peuvent se compléter plutôt que s’annuler.",
  "Un intermédiaire propose une introduction utile mais demande que son nom ne figure dans aucun compte rendu.",
  "Un document paraît probant jusqu’à ce qu’une date, une autorisation d’accès ou une chaîne de conservation doive être vérifiée.",
  "Une institution accepte de coopérer si la demande est précise, mais ne peut légalement communiquer certains éléments sans consentement ou procédure supplémentaire.",
  "Le messager blessé présente une preuve du passage sous Quartier de Fizi Piest ; il peut en expliquer une partie, mais son état et le temps disponible limitent l’entretien.",
  "Une personne présente propose d’aider à vérifier la preuve, à condition que son nom reste hors des notes : accepter protège son identité, mais complique la corroboration.",
  "Un contact lié au Réseau de Bis cherche à connaître la destination du groupe avant de partager ce qu’il sait ; ses informations ont une source et peuvent être incomplètes.",
  "Le groupe peut demander un accès ou une vérification par une voie institutionnelle, au prix d’un délai et d’une trace écrite susceptible d’attirer l’attention.",
  "Un indice secondaire permet de corroborer la preuve sans confirmer toute l’histoire : l’obtenir exige de choisir entre rapidité, discrétion et sécurité du messager.",
  "Le groupe peut rendre la preuve publique avant qu’elle soit enterrée, la négocier avec une faction rivale ou se retirer ; chaque option laisse aux autres acteurs la possibilité d’agir."
 ],
 "contradictionsToWatch": [
  "Ne pas transformer les groupes discrets en organisations omniscientes : leurs informations doivent avoir une source, un délai et un risque d’erreur.",
  "Ne pas traiter les lieux de départ comme des sites naturels ou des infrastructures hydrauliques sans établissement explicite de ces faits.",
  "Ne pas faire d’une procédure administrative une solution instantanée : délais, compétence, confidentialité et réputation doivent rester pertinents.",
  "Ne pas confondre héroïsme et immunité aux conséquences légales, sociales ou professionnelles."
 ],
 "provider": "openai",
 "model": "gpt-6-luna",
 "critiqueSummary": "Proposition cohérente sur les institutions, les preuves et les limites du savoir, mais insuffisamment alignée sur la campagne : elle substitue au messager blessé, au passage oublié et aux factions déjà établies un conflit municipal générique. Réviser sans fixer de nouveaux faits géographiques : ancrer les tensions au Bassin Fizi, donner au groupe des moyens concrets d’examiner la preuve et de choisir entre enquête, contact de faction ou retrait. Les groupes cachés restent des acteurs humains aux intérêts et aux informations bornés ; le Réseau de Bis et le Réseau de Stolbound doivent garder leurs rôles établis, sans être remplacés par de nouvelles factions."
}
```

### providerCreativeCritique

```json
{
 "version": "provider_creative_critique_v1",
 "subject": "world_foundry",
 "revisedSummary": "Proposition cohérente sur les institutions, les preuves et les limites du savoir, mais insuffisamment alignée sur la campagne : elle substitue au messager blessé, au passage oublié et aux factions déjà établies un conflit municipal générique. Réviser sans fixer de nouveaux faits géographiques : ancrer les tensions au Bassin Fizi, donner au groupe des moyens concrets d’examiner la preuve et de choisir entre enquête, contact de faction ou retrait. Les groupes cachés restent des acteurs humains aux intérêts et aux informations bornés ; le Réseau de Bis et le Réseau de Stolbound doivent garder leurs rôles établis, sans être remplacés par de nouvelles factions.",
 "strengths": [
  "Les limites institutionnelles — compétence, délais, confidentialité, réputation — soutiennent une enquête réaliste plutôt que de résoudre les problèmes par une autorité omnipotente.",
  "La distinction entre témoignage, rumeur et pièce vérifiable donne de bons leviers pour moduler la certitude et les coûts sans bloquer les indices essentiels.",
  "Les groupes cachés sont présentés comme humains, faillibles et exposés aux conséquences de leurs choix.",
  "La proposition respecte la modernité du cadre et n’introduit ni magie ni explication surnaturelle."
 ],
 "risks": [
  "Le Collectif de veille, la cellule municipale et le Cercle des Quais sont des ajouts non établis qui concurrencent les factions de campagne, notamment le Réseau de Bis et le Réseau de Stolbound.",
  "Les antécédents proposés sur la centralisation municipale, les demandes sans réponse et la formation du Cercle fixent une histoire qui n’est pas autorisée par le contexte fourni.",
  "Le texte évite prudemment les détails physiques, mais ne transforme pas le Bassin Fizi en scène jouable sous pression : le messager blessé et la preuve du passage sont absents.",
  "Les trajets et les lieux sont décrits de façon si abstraite que les choix immédiats — qui interroger, quoi vérifier, quel risque accepter — restent peu lisibles.",
  "La mention d’un « passage oublié » doit rester une piste matérielle à vérifier, pas devenir une propriété établie du terrain avant que la fiction ne la confirme."
 ],
 "revisedHooks": [
  "Le messager blessé présente une preuve du passage sous Quartier de Fizi Piest ; il peut en expliquer une partie, mais son état et le temps disponible limitent l’entretien.",
  "Une personne présente propose d’aider à vérifier la preuve, à condition que son nom reste hors des notes : accepter protège son identité, mais complique la corroboration.",
  "Un contact lié au Réseau de Bis cherche à connaître la destination du groupe avant de partager ce qu’il sait ; ses informations ont une source et peuvent être incomplètes.",
  "Le groupe peut demander un accès ou une vérification par une voie institutionnelle, au prix d’un délai et d’une trace écrite susceptible d’attirer l’attention.",
  "Un indice secondaire permet de corroborer la preuve sans confirmer toute l’histoire : l’obtenir exige de choisir entre rapidité, discrétion et sécurité du messager.",
  "Le groupe peut rendre la preuve publique avant qu’elle soit enterrée, la négocier avec une faction rivale ou se retirer ; chaque option laisse aux autres acteurs la possibilité d’agir."
 ],
 "keepInvariants": [
  "Cadre moderne, réaliste et héroïque ; aucune magie ni cause surnaturelle.",
  "Ne pas inférer de caractéristiques physiques, d’hydrologie, d’infrastructure ou de durée de trajet à partir du nom Bassin Fizi.",
  "Conserver l’objectif immédiat : nouer un premier contact et décider ensemble de la suite.",
  "Garder le messager blessé, la preuve d’un passage oublié sous Quartier de Fizi Piest, la valeur véritable de la route et l’obligation ancienne comme éléments de campagne, sans révéler prématurément la",
  "Respecter les rôles établis des fronts et factions : le Réseau de Bis est le véritable moteur ; le Réseau de Stolbound peut profiter de l’inaction autour du Bassin Fizi.",
  "Les institutions et réseaux ont des moyens, des informations, des délais et des risques limités ; aucune faction n’est omnisciente.",
  "Les indices essentiels restent accessibles : les revers changent le coût, la vitesse, la corroboration, l’exposition ou la sécurité, sans fermer l’enquête.",
  "Ne pas changer les règles Graphwrite Investigation ni imposer un jet, une activité ou une décision aux joueurs."
 ],
 "provider": "openai",
 "model": "gpt-6-luna"
}
```

### providerScenarioPlan

```json
{
 "version": "provider_scenario_plan_v1",
 "title": "Le relevé des tours",
 "summary": "Au Bassin Fizi, une vieille entente orale sur le partage des tâches reste interprétée différemment selon les habitudes collectives et contractuelles. Un relevé domestique récent semble attribuer à une personne une tâche qu’elle dit ne pas avoir acceptée. Le désaccord peut être clarifié par des témoignages, des notes ou une discussion avec les personnes concernées ; il peut aussi rester sans suite. Le groupe, présent pour ses affaires propres, choisit librement s’il veut aider, enquêter ou passer son chemin.",
 "tone": "Héroïque, réaliste et chaleureux ; une enquête de proximité où l’écoute et la prudence comptent davantage que la confrontation.",
 "openingPressure": "Le groupe a une raison personnelle de se trouver au Bassin Fizi et peut prendre le temps de se présenter, de régler ses affaires ou de choisir une activité commune. Dans un échange ordinaire, une personne mentionne que le relevé d’un tour de tâches ne correspond pas à son souvenir. Elle demande, sans insister, si quelqu’un peut l’aider à comparer les versions ; le groupe peut accepter, proposer une autre aide ou refuser.",
 "openingLocation": "Bassin Fizi",
 "regionPlaceRefs": [],
 "openApproaches": [],
 "fronts": [
  {
   "name": "Interprétations divergentes",
   "pressure": "Si personne ne s’en mêle, les personnes concernées peuvent conserver chacune leur version et ajuster leurs futurs échanges en conséquence ; aucune confrontation n’est inévitable."
  },
  {
   "name": "Confiance dans les notes",
   "pressure": "Si le relevé circule sans contexte, certains peuvent le prendre pour une preuve décisive et d’autres pour un document incomplet, ce qui modifie la confiance accordée à la personne qui l’a conservé."
  }
 ],
 "beats": [
  {
   "label": "Prendre ses marques",
   "purpose": "Laisser le groupe parler de ses raisons d’être là et décider s’il souhaite participer à une affaire locale."
  },
  {
   "label": "Comparer les versions",
   "purpose": "Permettre de distinguer souvenir, note et interprétation sans faire d’une seule source une preuve totale."
  },
  {
   "label": "Choisir quoi faire de l’incertitude",
   "purpose": "Faire émerger des options concrètes : demander une clarification, partager les éléments avec prudence, aider à renouer le dialogue ou se retirer."
  }
 ],
 "npcHooks": [
  "Une personne concernée veut que sa parole soit entendue, mais ne souhaite pas que son nom soit ajouté à des notes diffusées largement.",
  "Un membre du Collectif de veille de Fizi peut aider à distinguer témoignage et pièce vérifiable ; il tient à ne pas publier une accusation incertaine.",
  "Un contact lié au Réseau de Bis peut proposer une conversation en échange de savoir ce que le groupe compte faire ; ses informations peuvent être partielles.",
  "Le Réseau de Stolbound peut être approché pour discuter de ses intérêts dans le quartier, sans présumer de ce qu’il sait de ce désaccord."
 ],
 "memorySeeds": [
  "Au Bassin Fizi, une entente orale ancienne fait l’objet de lectures différentes, sans cause vérifiée.",
  "Le groupe a choisi — ou non — d’aider à clarifier un relevé de tâches contesté.",
  "Aster Quill souhaite que sa note soit comprise dans son contexte et ne prouve pas la cause du désaccord.",
  "La personne concernée ne souhaite pas que son nom circule largement dans des notes.",
  "Le Collectif de veille de Fizi distingue témoignage, observation et interprétation avant toute publication.",
  "Le contact du Réseau de Bis demande les intentions du groupe avant de partager des informations partielles.",
  "Le contact du Réseau de Stolbound peut discuter des intérêts de son réseau sans être présumé informé du désaccord."
 ],
 "leadWeb": [],
 "raw": {
  "title": "Le relevé des tours",
  "summary": "Au Bassin Fizi, une vieille entente orale sur le partage des tâches reste interprétée différemment selon les habitudes collectives et contractuelles. Un relevé domestique récent semble attribuer à une personne une tâche qu’elle dit ne pas avoir acceptée. Le désaccord peut être clarifié par des témoignages, des notes ou une discussion avec les personnes concernées ; il peut aussi rester sans suite. Le groupe, présent pour ses affaires propres, choisit librement s’il veut aider, enquêter ou passer son chemin.",
  "publicWorldBrief": "Le Bassin Fizi réunit des habitants, des échanges de quartier et des pratiques de coopération. Les termes d’une entente orale ancienne y sont compris de façons différentes : certains privilégient les accords entre personnes, d’autres la répartition décidée collectivement. Les relevés et les souvenirs peuvent aider, sans suffire à trancher seuls.",
  "tone": "Héroïque, réaliste et chaleureux ; une enquête de proximité où l’écoute et la prudence comptent davantage que la confrontation.",
  "knowledge": [
   {
    "id": "entente-orale",
    "title": "Une entente discutée",
    "text": "Une ancienne entente orale liée au Bassin Fizi est interprétée de deux façons : certains estiment que les termes ont changé, tandis que d’autres pensent que la charge avait été répartie collectivement. La cause de cette divergence n’est pas vérifiée.",
    "visibility": "shared",
    "requires": {
     "skillId": "investigation",
     "minimum": 0
    },
    "tags": [
     "Bassin Fizi",
     "entente",
     "interprétations"
    ]
   },
   {
    "id": "pratiques-de-voisinage",
    "title": "Deux habitudes de coopération",
    "text": "Dans le Bassin Fizi, des arrangements entre particuliers et des décisions collectives coexistent. Ils peuvent conduire à des attentes différentes sans que l’une des interprétations prouve à elle seule ce qui s’est passé.",
    "visibility": "shared",
    "requires": {
     "skillId": "social",
     "minimum": 0
    },
    "tags": [
     "coopération",
     "accords",
     "quartier"
    ]
   }
  ],
  "openingPressure": "Le groupe a une raison personnelle de se trouver au Bassin Fizi et peut prendre le temps de se présenter, de régler ses affaires ou de choisir une activité commune. Dans un échange ordinaire, une personne mentionne que le relevé d’un tour de tâches ne correspond pas à son souvenir. Elle demande, sans insister, si quelqu’un peut l’aider à comparer les versions ; le groupe peut accepter, proposer une autre aide ou refuser.",
  "fronts": [
   {
    "name": "Interprétations divergentes",
    "pressure": "Si personne ne s’en mêle, les personnes concernées peuvent conserver chacune leur version et ajuster leurs futurs échanges en conséquence ; aucune confrontation n’est inévitable."
   },
   {
    "name": "Confiance dans les notes",
    "pressure": "Si le relevé circule sans contexte, certains peuvent le prendre pour une preuve décisive et d’autres pour un document incomplet, ce qui modifie la confiance accordée à la personne qui l’a conservé."
   }
  ],
  "beats": [
   {
    "label": "Prendre ses marques",
    "purpose": "Laisser le groupe parler de ses raisons d’être là et décider s’il souhaite participer à une affaire locale."
   },
   {
    "label": "Comparer les versions",
    "purpose": "Permettre de distinguer souvenir, note et interprétation sans faire d’une seule source une preuve totale."
   },
   {
    "label": "Choisir quoi faire de l’incertitude",
    "purpose": "Faire émerger des options concrètes : demander une clarification, partager les éléments avec prudence, aider à renouer le dialogue ou se retirer."
   }
  ],
  "npcHooks": [
   "Une personne concernée veut que sa parole soit entendue, mais ne souhaite pas que son nom soit ajouté à des notes diffusées largement.",
   "Un membre du Collectif de veille de Fizi peut aider à distinguer témoignage et pièce vérifiable ; il tient à ne pas publier une accusation incertaine.",
   "Un contact lié au Réseau de Bis peut proposer une conversation en échange de savoir ce que le groupe compte faire ; ses informations peuvent être partielles.",
   "Le Réseau de Stolbound peut être approché pour discuter de ses intérêts dans le quartier, sans présumer de ce qu’il sait de ce désaccord."
  ],
  "causalThreadIds": [
   "hook.world-la-ville-de-gral-56b2140bb2-cbev-world-la-.0d582dd5c8"
  ],
  "threadApplications": [
   {
    "threadId": "hook.world-la-ville-de-gral-56b2140bb2-cbev-world-la-.0d582dd5c8",
    "factIds": [
     "cbev.world-la-ville-de-gral-56b2140bb2-shared_access_.b0971b662b"
    ],
    "situationUse": "L’entente orale ancienne est le contexte commun du désaccord, pas la preuve de sa cause. La lecture contractuelle et la lecture collective ouvrent deux pistes de discussion. Le groupe peut comparer les récits, demander une clarification à une personne concernée, ou ne pas intervenir.",
    "ifIgnored": "Les personnes concernées peuvent continuer à organiser leurs échanges selon leurs propres interprétations ; la divergence peut rester limitée à leurs arrangements."
   }
  ],
  "memorySeeds": [
   "Au Bassin Fizi, une entente orale ancienne fait l’objet de lectures différentes, sans cause vérifiée.",
   "Le groupe a choisi — ou non — d’aider à clarifier un relevé de tâches contesté."
  ],
  "completionMode": "clock_and_requirements",
  "characterBriefs": [
   {
    "id": "ai_mara",
    "biography": "Enquêtrice attentive aux détails, Mara a déjà aidé le Collectif de veille de Fizi à classer des témoignages sans les présenter comme des preuves définitives. Elle est au Bassin Fizi pour accompagner le groupe et aimerait repartir avec une méthode de vérification que les personnes concernées acceptent. Elle respecte les refus de témoigner, mais préfère confirmer les faits avant de donner son avis.",
    "motivation": "Obtenir l’accord des personnes concernées pour comparer au moins deux versions sans diffuser de nom ni de conclusion prématurée."
   },
   {
    "id": "ai_holt",
    "biography": "Médecin habitué à aider ses proches dans des tâches quotidiennes, Holt a récemment constaté qu’un souvenir partagé peut diverger sans qu’aucune personne cherche à tromper les autres. Il accompagne le groupe au Bassin Fizi et connaît la valeur pratique des arrangements de voisinage, sans être partie prenante de cette entente. Il veut éviter qu’une démarche d’aide ne devienne une accusation.",
    "motivation": "Aider à trouver une façon de clarifier le malentendu qui laisse aux personnes concernées le choix de s’expliquer ou non."
   },
   {
    "id": "npc_1",
    "biography": "Aster Quill conserve une note personnelle sur la répartition d’une tâche et l’a déjà montrée à une personne concernée. Il est présent dans le Bassin Fizi pour ses échanges habituels. Il pense que la note peut aider, mais sait qu’elle ne consigne pas nécessairement toute la conversation.",
    "motivation": "Faire vérifier sa note sans qu’elle soit présentée comme une preuve complète."
   },
   {
    "id": "npc_2",
    "biography": "Narek Sorn, agent de pression, s’intéresse aux arrangements qui peuvent influencer les relations du Bassin Fizi. Il peut poser des questions sur les intentions du groupe, mais ne connaît pas automatiquement la cause du désaccord ni le contenu des témoignages privés.",
    "motivation": "Comprendre si le groupe compte rendre l’affaire publique, afin de décider s’il vaut la peine de lui proposer une conversation."
   },
   {
    "id": "npc:local:a",
    "biography": "Traia Yaimplauss accueille les échanges ordinaires au Bassin Fizi. Elle a entendu des versions différentes de l’entente, sans assister nécessairement à sa formulation initiale. Elle peut proposer un moment calme pour que les personnes concernées se parlent, si elles le souhaitent.",
    "motivation": "Préserver une relation de voisinage praticable sans être désignée comme arbitre."
   },
   {
    "id": "npc:local:b",
    "biography": "Yieia Kussnal s’occupe de l’étage où certaines personnes se croisent et connaît les habitudes de circulation des notes et des messages. Elle préfère vérifier à qui appartient un document avant d’en parler et n’a aucune obligation de le remettre au groupe.",
    "motivation": "Éviter qu’un relevé privé soit transmis sans l’accord de la personne qui le détient."
   }
  ],
  "hiddenTruth": "Aucune explication cachée n’est nécessaire : la cause de la divergence reste inconnue et peut ne jamais être établie.",
  "objective": "Aider, si le groupe le souhaite, les personnes concernées à comparer leurs versions du relevé et à choisir comment poursuivre leurs arrangements. L’enquête peut aboutir à une clarification partielle, à un accord sur la suite ou à un retrait respectueux.",
  "openingLocation": "Bassin Fizi",
  "openSituation": {
   "premise": "Pendant que le groupe règle ses affaires au Bassin Fizi, un désaccord modeste sur un relevé de tâches offre une occasion facultative de mettre en pratique l’écoute, l’observation et la vérification. L’ancienne entente orale fournit un contexte, pas une explication démontrée.",
   "handles": [
    {
     "id": "comparer-les-recit",
     "activity": "social",
     "channel": "conversation",
     "threadId": "hook.world-la-ville-de-gral-56b2140bb2-cbev-world-la-.0d582dd5c8",
     "factIds": [
      "cbev.world-la-ville-de-gral-56b2140bb2-shared_access_.b0971b662b"
     ],
     "placeId": "place.world-la-ville-de-gral-56b2140bb2-bassin-fizi.7a3ab74dc2",
     "offer": "Proposer aux personnes concernées une conversation où chacune peut exposer ce qu’elle croit avoir accepté, ou choisir de ne pas participer.",
     "possibleChange": "Si elles consentent, leurs versions respectives peuvent être consignées séparément ; cela clarifie les accords et obligations dont chacune se réclame, sans trancher la cause."
    },
    {
     "id": "examiner-la-note",
     "activity": "investigation",
     "channel": "document",
     "threadId": "hook.world-la-ville-de-gral-56b2140bb2-cbev-world-la-.0d582dd5c8",
     "factIds": [
      "cbev.world-la-ville-de-gral-56b2140bb2-shared_access_.b0971b662b"
     ],
     "placeId": "place.world-la-ville-de-gral-56b2140bb2-bassin-fizi.7a3ab74dc2",
     "offer": "Demander à Aster Quill, s’il est d’accord, de montrer sa note et de préciser quand et pourquoi il l’a rédigée.",
     "possibleChange": "Une comparaison prudente peut établir ce que la note consigne réellement, ou laisser un doute explicite si elle ne suffit pas."
    },
    {
     "id": "prendre-du-recul",
     "activity": "social",
     "channel": "personal_choice",
     "threadId": "hook.world-la-ville-de-gral-56b2140bb2-cbev-world-la-.0d582dd5c8",
     "factIds": [
      "cbev.world-la-ville-de-gral-56b2140bb2-shared_access_.b0971b662b"
     ],
     "placeId": "place.world-la-ville-de-gral-56b2140bb2-bassin-fizi.7a3ab74dc2",
     "offer": "Décliner l’aide, poursuivre les affaires propres du groupe ou proposer une aide différente qui ne demande aucun témoignage.",
     "possibleChange": "Les personnes concernées gardent la maîtrise de leur désaccord ; le groupe ne prend pas d’obligation d’enquête."
    },
    {
     "id": "demander-un-tiers",
     "activity": "investigation",
     "channel": "testimony",
     "threadId": "hook.world-la-ville-de-gral-56b2140bb2-cbev-world-la-.0d582dd5c8",
     "factIds": [
      "cbev.world-la-ville-de-gral-56b2140bb2-shared_access_.b0971b662b"
     ],
     "placeId": "place.world-la-ville-de-gral-56b2140bb2-bassin-fizi.7a3ab74dc2",
     "offer": "Solliciter séparément un témoignage, ou demander au Collectif de veille de Fizi comment il distingue une observation directe d’une interprétation.",
     "possibleChange": "Un témoignage consenti peut corroborer un détail ou révéler une divergence supplémentaire ; il ne confirme pas toute l’histoire."
    }
   ],
   "ifIgnored": "Le groupe peut poursuivre ses propres affaires. Les personnes concernées gardent leurs interprétations et décideront elles-mêmes si elles souhaitent reparler de l’arrangement."
  }
 },
 "causalThreadBinding": {
  "selectedIds": [
   "hook.world-la-ville-de-gral-56b2140bb2-cbev-world-la-.0d582dd5c8"
  ],
  "rejectedIds": [],
  "rejectedFactIds": [],
  "status": "linked",
  "applicationStatus": "referenced",
  "applications": [
   {
    "threadId": "hook.world-la-ville-de-gral-56b2140bb2-cbev-world-la-.0d582dd5c8",
    "factIds": [
     "cbev.world-la-ville-de-gral-56b2140bb2-shared_access_.b0971b662b"
    ],
    "situationUse": "L’entente orale ancienne est le contexte commun du désaccord, pas la preuve de sa cause. La lecture contractuelle et la lecture collective ouvrent deux pistes de discussion. Le groupe peut comparer les récits, demander une clarification à une personne concernée, ou ne pas intervenir.",
    "ifIgnored": "Les personnes concernées peuvent continuer à organiser leurs échanges selon leurs propres interprétations ; la divergence peut rester limitée à leurs arrangements."
   }
  ],
  "outcomesCommitted": false
 },
 "openSituation": {
  "version": "open_situation_v1",
  "status": "structured_proposal",
  "activities": [
   "social",
   "investigation"
  ],
  "premise": "Pendant que le groupe règle ses affaires au Bassin Fizi, un désaccord modeste sur un relevé de tâches offre une occasion facultative de mettre en pratique l’écoute, l’observation et la vérification. L’ancienne entente orale fournit un contexte, pas une explication démontrée.",
  "handles": [
   {
    "id": "comparer-les-recit",
    "activity": "social",
    "channel": "conversation",
    "threadId": "hook.world-la-ville-de-gral-56b2140bb2-cbev-world-la-.0d582dd5c8",
    "factIds": [
     "cbev.world-la-ville-de-gral-56b2140bb2-shared_access_.b0971b662b"
    ],
    "placeId": "place.world-la-ville-de-gral-56b2140bb2-bassin-fizi.7a3ab74dc2",
    "offer": "Proposer aux personnes concernées une conversation où chacune peut exposer ce qu’elle croit avoir accepté, ou choisir de ne pas participer.",
    "possibleChange": "Si elles consentent, leurs versions respectives peuvent être consignées séparément ; cela clarifie les accords et obligations dont chacune se réclame, sans trancher la cause.",
    "optional": true,
    "outcomesCommitted": false
   },
   {
    "id": "examiner-la-note",
    "activity": "investigation",
    "channel": "document",
    "threadId": "hook.world-la-ville-de-gral-56b2140bb2-cbev-world-la-.0d582dd5c8",
    "factIds": [
     "cbev.world-la-ville-de-gral-56b2140bb2-shared_access_.b0971b662b"
    ],
    "placeId": "place.world-la-ville-de-gral-56b2140bb2-bassin-fizi.7a3ab74dc2",
    "offer": "Demander à Aster Quill, s’il est d’accord, de montrer sa note et de préciser quand et pourquoi il l’a rédigée.",
    "possibleChange": "Une comparaison prudente peut établir ce que la note consigne réellement, ou laisser un doute explicite si elle ne suffit pas.",
    "optional": true,
    "outcomesCommitted": false
   },
   {
    "id": "prendre-du-recul",
    "activity": "social",
    "channel": "personal_choice",
    "threadId": "hook.world-la-ville-de-gral-56b2140bb2-cbev-world-la-.0d582dd5c8",
    "factIds": [
     "cbev.world-la-ville-de-gral-56b2140bb2-shared_access_.b0971b662b"
    ],
    "placeId": "place.world-la-ville-de-gral-56b2140bb2-bassin-fizi.7a3ab74dc2",
    "offer": "Décliner l’aide, poursuivre les affaires propres du groupe ou proposer une aide différente qui ne demande aucun témoignage.",
    "possibleChange": "Les personnes concernées gardent la maîtrise de leur désaccord ; le groupe ne prend pas d’obligation d’enquête.",
    "optional": true,
    "outcomesCommitted": false
   },
   {
    "id": "demander-un-tiers",
    "activity": "investigation",
    "channel": "testimony",
    "threadId": "hook.world-la-ville-de-gral-56b2140bb2-cbev-world-la-.0d582dd5c8",
    "factIds": [
     "cbev.world-la-ville-de-gral-56b2140bb2-shared_access_.b0971b662b"
    ],
    "placeId": "place.world-la-ville-de-gral-56b2140bb2-bassin-fizi.7a3ab74dc2",
    "offer": "Solliciter séparément un témoignage, ou demander au Collectif de veille de Fizi comment il distingue une observation directe d’une interprétation.",
    "possibleChange": "Un témoignage consenti peut corroborer un détail ou révéler une divergence supplémentaire ; il ne confirme pas toute l’histoire.",
    "optional": true,
    "outcomesCommitted": false
   }
  ],
  "ifIgnored": "Le groupe peut poursuivre ses propres affaires. Les personnes concernées gardent leurs interprétations et décideront elles-mêmes si elles souhaitent reparler de l’arrangement.",
  "outcomesCommitted": false
 }
}
```

### openSituation

```json
{
 "version": "open_situation_v1",
 "status": "structured_proposal",
 "activities": [
  "social",
  "investigation"
 ],
 "premise": "Pendant que le groupe règle ses affaires au Bassin Fizi, un désaccord modeste sur un relevé de tâches offre une occasion facultative de mettre en pratique l’écoute, l’observation et la vérification. L’ancienne entente orale fournit un contexte, pas une explication démontrée.",
 "handles": [
  {
   "id": "comparer-les-recit",
   "activity": "social",
   "channel": "conversation",
   "threadId": "hook.world-la-ville-de-gral-56b2140bb2-cbev-world-la-.0d582dd5c8",
   "factIds": [
    "cbev.world-la-ville-de-gral-56b2140bb2-shared_access_.b0971b662b"
   ],
   "placeId": "place.world-la-ville-de-gral-56b2140bb2-bassin-fizi.7a3ab74dc2",
   "offer": "Proposer aux personnes concernées une conversation où chacune peut exposer ce qu’elle croit avoir accepté, ou choisir de ne pas participer.",
   "possibleChange": "Si elles consentent, leurs versions respectives peuvent être consignées séparément ; cela clarifie les accords et obligations dont chacune se réclame, sans trancher la cause.",
   "optional": true,
   "outcomesCommitted": false
  },
  {
   "id": "examiner-la-note",
   "activity": "investigation",
   "channel": "document",
   "threadId": "hook.world-la-ville-de-gral-56b2140bb2-cbev-world-la-.0d582dd5c8",
   "factIds": [
    "cbev.world-la-ville-de-gral-56b2140bb2-shared_access_.b0971b662b"
   ],
   "placeId": "place.world-la-ville-de-gral-56b2140bb2-bassin-fizi.7a3ab74dc2",
   "offer": "Demander à Aster Quill, s’il est d’accord, de montrer sa note et de préciser quand et pourquoi il l’a rédigée.",
   "possibleChange": "Une comparaison prudente peut établir ce que la note consigne réellement, ou laisser un doute explicite si elle ne suffit pas.",
   "optional": true,
   "outcomesCommitted": false
  },
  {
   "id": "prendre-du-recul",
   "activity": "social",
   "channel": "personal_choice",
   "threadId": "hook.world-la-ville-de-gral-56b2140bb2-cbev-world-la-.0d582dd5c8",
   "factIds": [
    "cbev.world-la-ville-de-gral-56b2140bb2-shared_access_.b0971b662b"
   ],
   "placeId": "place.world-la-ville-de-gral-56b2140bb2-bassin-fizi.7a3ab74dc2",
   "offer": "Décliner l’aide, poursuivre les affaires propres du groupe ou proposer une aide différente qui ne demande aucun témoignage.",
   "possibleChange": "Les personnes concernées gardent la maîtrise de leur désaccord ; le groupe ne prend pas d’obligation d’enquête.",
   "optional": true,
   "outcomesCommitted": false
  },
  {
   "id": "demander-un-tiers",
   "activity": "investigation",
   "channel": "testimony",
   "threadId": "hook.world-la-ville-de-gral-56b2140bb2-cbev-world-la-.0d582dd5c8",
   "factIds": [
    "cbev.world-la-ville-de-gral-56b2140bb2-shared_access_.b0971b662b"
   ],
   "placeId": "place.world-la-ville-de-gral-56b2140bb2-bassin-fizi.7a3ab74dc2",
   "offer": "Solliciter séparément un témoignage, ou demander au Collectif de veille de Fizi comment il distingue une observation directe d’une interprétation.",
   "possibleChange": "Un témoignage consenti peut corroborer un détail ou révéler une divergence supplémentaire ; il ne confirme pas toute l’histoire.",
   "optional": true,
   "outcomesCommitted": false
  }
 ],
 "ifIgnored": "Le groupe peut poursuivre ses propres affaires. Les personnes concernées gardent leurs interprétations et décideront elles-mêmes si elles souhaitent reparler de l’arrangement.",
 "outcomesCommitted": false
}
```


## Session `9656a28d` (démo locale) — Le domaine de Work

- [MJ] (opening_scene_frame) Havre de Cai

Quelque chose mérite votre attention, mais rien ne vous force encore à intervenir. Commencez par établir ce que vous cherchez, confronter vos connaissances et choisir une piste à examiner.
- [MJ] (table_broadcast) Flouen Nus tente une action.
- [MJ] (fault_containment_minimum_continuity) Le MJ n’a pas pu confirmer la réponse à votre contribution. Votre texte reste enregistré ; consultez son état dans le suivi avant de poursuivre. Cette indisponibilité n’ajoute aucun événement à la scène. Les résultats déjà validés restent conservés.
