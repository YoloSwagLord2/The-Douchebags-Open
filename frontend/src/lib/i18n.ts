export type Language = 'en' | 'nl';

const translations = {
  en: {
    // Auth
    'auth.email': 'Email',
    'auth.username': 'Username',
    'auth.usernamePlaceholder': 'Enter your username',
    'auth.password': 'Password',
    'auth.login': 'Enter the clubhouse',
    'auth.loginHeader': 'LOCAL TOURNAMENT CONTROL',
    'auth.subtitle': 'Mobile-first scoring, live standings, secret side games, and a proper event-day control room.',

    // App shell
    'app.eyebrow': 'The Douchebags Open',
    'app.title': 'Tournament Control',
    'app.signOut': 'Sign out',
    'app.loading': 'Loading your tournament deck…',
    'theme.light': 'Light',
    'theme.dark': 'Dark',

    // Navigation
    'nav.players': 'Players',
    'nav.courses': 'Courses',
    'nav.events': 'Events',
    'nav.board': 'Leaderboard',
    'nav.rules': 'Rules',
    'nav.inbox': 'Inbox',
    'nav.scores': 'Score',
    'nav.gallery': 'Gallery',
    'nav.bonuses': 'Bonuses',
    'nav.achievements': 'Achievements',
    'nav.notifications': 'Notifications',
    'nav.appearance': 'Theme',
    'nav.admin': 'Admin',

    // Player Management
    'players.eyebrow': 'Player setup',
    'players.createTitle': 'Create player',
    'players.create': 'Create player',
    'players.update': 'Update selected player',
    'players.rosterEyebrow': 'Roster',
    'players.existingPlayers': 'Existing players',
    'players.name': 'Name',
    'players.username': 'Username',
    'players.hcp': 'Handicap',
    'players.role': 'Role',
    'players.photoUpload': 'Upload photo for selected player',
    'players.active': 'Active',
    'players.player': 'Player',
    'players.admin': 'Player + admin',
    'players.newPassword': 'New password (leave blank to keep current)',

    // Courses
    'courses.eyebrow': 'Course architect',
    'courses.createTitle': 'Create course',
    'courses.save': 'Save course',
    'courses.update': 'Update course',
    'courses.delete': 'Delete course',
    'courses.deleteConfirm': 'Delete this course? This cannot be undone.',
    'courses.updated': 'Course updated',
    'courses.libraryEyebrow': 'Library',
    'courses.libraryTitle': 'Configured courses',
    'courses.editingEyebrow': 'Editing',
    'courses.hole': 'Hole',
    'courses.name': 'Course name',
    'courses.slope': 'Slope rating',
    'courses.rating': 'Course rating',
    'courses.holePar': 'Par',
    'courses.holeStrokeIndex': 'Stroke index',
    'courses.holeDistance': 'Distance (m)',
    'courses.holeCount': 'Course length',
    'courses.nineHoles': '9 holes',
    'courses.eighteenHoles': '18 holes',
    'courses.holeImageNone': 'No image yet',
    'courses.holeImageUpload': 'Upload image',
    'courses.holeImageReplace': 'Replace image',
    'courses.holeImageRemove': 'Remove',
    'courses.holeImageSaveFirst': 'Save the course first to upload images',

    // Appearance
    'appearance.eyebrow': 'Appearance',
    'appearance.title': 'Background images',

    // Tournaments / Events
    'tournaments.eyebrow': 'Event desk',
    'tournaments.workingEyebrow': 'Working event',
    'tournaments.createTitle': 'Create tournament',
    'tournaments.create': 'Create event',
    'tournaments.name': 'Event name',
    'tournaments.date': 'Date',
    'tournaments.rosterEyebrow': 'Roster',
    'tournaments.rosterTitle': 'Assign players',
    'tournaments.saveRoster': 'Save roster',
    'tournaments.rosterSaved': 'Roster saved',
    'tournaments.close': 'Close tournament',
    'tournaments.closing': 'Closing…',
    'tournaments.closed': 'Tournament closed',
    'tournaments.closeConfirm': 'Close "{name}"? All rounds will be locked and nobody can change scores.',
    'tournaments.closeMissing': 'Not every score is in: {missing}. Close anyway?',
    'tournaments.winnerStableford': 'Winner Stableford',
    'tournaments.winnerBonus': 'Winner including bonus',
    'tournaments.reopenHint': 'Need a correction? Unlock the round on the Rounds page.',
    'leaderboard.winner': 'Winner',
    'leaderboard.sharedWinners': 'Shared winners',

    // Rounds
    'rounds.eyebrow': 'Round factory',
    'rounds.controlEyebrow': 'Control',
    'rounds.createTitle': 'Create round',
    'rounds.create': 'Create round',
    'rounds.title': 'Rounds',
    'rounds.selectTournament': 'Tournament',
    'rounds.selectCourse': 'Course',
    'rounds.round': 'Round',
    'rounds.lock': 'Lock round',
    'rounds.locked': 'Locked',
    'rounds.unlock': 'Unlock round',

    // Score entry
    'score.eyebrow': 'Score entry',
    'score.noActiveRound': 'No active round',
    'score.enterScores': 'Enter your scores',
    'score.hole': 'Hole',
    'score.par': 'Par',
    'score.si': 'S.I.',
    'score.gross': 'Gross',
    'score.net': 'Net',
    'score.stableford': 'Stableford',
    'score.official': 'Stableford',
    'score.bonus': 'Bonus',
    'score.adj': 'Adj.',
    'score.scoreLabel': 'Score',
    'score.stb': 'STB',
    'score.previous': 'Previous',
    'score.next': 'Next',
    'score.saveAndContinue': 'Save and continue',
    'score.loading': 'Loading hole data…',
    'score.roundLocked': 'Round locked',
    'score.pendingOne': '1 score is waiting for a connection. It will be sent automatically.',
    'score.pendingMany': '{count} scores are waiting for a connection. They will be sent automatically.',
    'score.pendingMark': 'Not sent yet',
    'score.saving': 'Saving…',
    'score.roundTracker': 'Round tracker',
    'score.roundTrackerTitle': 'Players in your round',
    'score.roundTrackerLive': 'Live',
    'score.roundTrackerLoading': 'Updating…',
    'score.roundTrackerOffline': 'Offline',
    'score.roundTrackerEmpty': 'No other players in this round yet.',

    // Gallery
    'gallery.eyebrow': 'Event gallery',
    'gallery.title': 'Photos and videos',
    'gallery.subtitle': 'Player moments from the course, collected as they happen.',
    'gallery.openCameraUpload': 'Add photo or video',
    'gallery.openCameraForHole': 'Open camera for this hole',
    'gallery.filters': 'Gallery filters',
    'gallery.allRounds': 'All rounds',
    'gallery.all': 'All',
    'gallery.photos': 'Photos',
    'gallery.videos': 'Videos',
    'gallery.loading': 'Loading gallery…',
    'gallery.emptyTitle': 'No media yet',
    'gallery.emptySubtitle': 'The first upload will appear here for every logged-in player.',
    'gallery.itemBy': 'Gallery item by',
    'gallery.video': 'Video',
    'gallery.likes': 'likes',
    'gallery.media': 'Gallery media',
    'gallery.deleteMedia': 'Delete media',
    'gallery.like': 'Like',
    'gallery.unlike': 'Unlike',
    'gallery.delete': 'Delete',
    'gallery.addComment': 'Add a comment',
    'gallery.post': 'Post',
    'gallery.addToGallery': 'Add to gallery',
    'gallery.cancel': 'Cancel',
    'gallery.uploading': 'Uploading…',
    'gallery.publish': 'Publish',
    'gallery.uploadFailed': 'Upload failed',
    'gallery.camera': 'Camera',
    'gallery.chooseFile': 'Choose file',
    'gallery.hole': 'Hole',
    'gallery.roundMoment': 'Round moment',
    'gallery.caption': 'Caption',
    'gallery.optionalCaption': 'Optional caption',
    'gallery.loadError': 'Failed to load gallery',

    // Leaderboard
    'leaderboard.currentLeader': 'Current leader',
    'leaderboard.currentNumber1': 'Current number one',
    'leaderboard.progressTitle': 'Stableford progress — top 3',
    'leaderboard.progressLoading': 'Loading…',
    'leaderboard.progressError': 'Failed to load data',
    'leaderboard.progressNoData': 'No data yet',
    'leaderboard.progressXAxis': 'Holes',
    'leaderboard.progressYAxis': 'STB',
    'leaderboard.scoreboard': 'Scoreboard',
    'leaderboard.scoreboardPerRound': 'Scoreboard — Stableford points per round',
    'leaderboard.roundLeaderboard': 'Round leaderboard',
    'leaderboard.tournamentLeaderboard': 'Tournament leaderboard',
    'leaderboard.subtitle': 'Official Stableford-based standings and bonus-adjusted rankings.',
    'leaderboard.player': 'Player',
    'leaderboard.total': 'Total',
    'leaderboard.loading': 'Loading scoreboard…',
    'leaderboard.loadError': 'Could not load scoreboard data. Check that the backend is running.',
    'leaderboard.holesLogged': 'holes',
    'leaderboard.selectEvent': 'Select event',
    'leaderboard.noTournaments': 'No tournaments configured yet',
    'leaderboard.selectToView': 'Select a tournament above to view the leaderboard.',
    'leaderboard.noRoundsYet': 'No rounds have been set up for this tournament yet.',
    'leaderboard.noPlayersYet': 'No players assigned to this tournament yet.',
    'leaderboard.official': 'STB',
    'leaderboard.bonus': 'BNS',
    'leaderboard.bonusAdj': 'Bonus Adj.',
    'leaderboard.net': 'Net',
    'leaderboard.gross': 'GRS',

    // Bonuses
    'bonuses.eyebrow': 'Secret wins',
    'bonuses.title': 'Unlocked bonus rules',

    // Achievements
    'achievements.eyebrow': 'Exceptional moments',
    'achievements.title': 'Achievement history',

    // Bonus rules
    'bonusRules.eyebrow': 'Hidden side games',
    'bonusRules.createTitle': 'Create bonus rule',
    'bonusRules.save': 'Save bonus rule',
    'bonusRules.scopeRound': 'Round scoped',
    'bonusRules.scopeTournament': 'Tournament scoped',
    'bonusRules.selectScope': 'Select scope',

    // Achievement rules
    'achievementRules.eyebrow': 'Exceptional events',
    'achievementRules.createTitle': 'Create achievement rule',
    'achievementRules.save': 'Save achievement rule',
    'achievementRules.scopeRound': 'Round scoped',
    'achievementRules.scopeTournament': 'Tournament scoped',
    'achievementRules.selectScope': 'Select scope',
    'achievementRules.iconStar': 'Star',
    'achievementRules.iconAce': 'Ace',
    'achievementRules.iconFlame': 'Flame',
    'achievementRules.iconTrophy': 'Trophy',

    // Notifications
    'notifications.eyebrow': 'Message centre',
    'notifications.title': 'Push notification',
    'notifications.centreEyebrow': 'Notification centre',
    'notifications.centreTitle': 'Messages and event alerts',
    'notifications.priorityLow': 'Low',
    'notifications.priorityNormal': 'Normal',
    'notifications.priorityHigh': 'High',
    'notifications.targetAll': 'All users',
    'notifications.targetIndividual': 'One player',
    'notifications.targetRound': 'Round roster',
    'notifications.targetTournament': 'Tournament roster',
    'notifications.selectPlayer': 'Select player',

    // Validation Errors
    'validation.required': 'This field is required',
    'validation.invalidEmail': 'Invalid email address',
    'validation.passwordTooShort': 'Password must be at least 8 characters',
    'validation.emailInUse': 'Email is already in use',
    'validation.usernameInUse': 'Username is already taken',
    'validation.invalidCredentials': 'Invalid credentials',

    // Form Errors
    'error.failedToCreate': 'Failed to create player',
    'error.failedToUpdate': 'Failed to update player',
    'error.photoUploadFailed': 'Photo upload failed',
  },
  nl: {
    // Auth
    'auth.email': 'E-mailadres',
    'auth.username': 'Gebruikersnaam',
    'auth.usernamePlaceholder': 'Voer je gebruikersnaam in',
    'auth.password': 'Wachtwoord',
    'auth.login': 'Login',
    'auth.loginHeader': 'LOKAAL TOERNOOI BEHEER',
    'auth.subtitle': 'Alles wat je nodig hebt voor The Douchebags Open!',

    // App shell
    'app.eyebrow': 'The Douchebags Open',
    'app.title': 'Toernooi Beheer',
    'app.signOut': 'Uitloggen',
    'app.loading': 'Toernooioverzicht laden…',
    'theme.light': 'Licht',
    'theme.dark': 'Donker',

    // Navigation
    'nav.players': 'Spelers',
    'nav.courses': 'Banen',
    'nav.events': 'Events',
    'nav.board': 'Ranglijst',
    'nav.rules': 'Regels',
    'nav.inbox': 'Inbox',
    'nav.scores': 'Score',
    'nav.gallery': 'Galerij',
    'nav.bonuses': 'Bonussen',
    'nav.achievements': 'Prestaties',
    'nav.notifications': 'Meldingen',
    'nav.appearance': 'Thema',
    'nav.admin': 'Beheer',

    // Player Management
    'players.eyebrow': 'Speler beheer',
    'players.createTitle': 'Speler aanmaken',
    'players.create': 'Speler aanmaken',
    'players.update': 'Geselecteerde speler bijwerken',
    'players.rosterEyebrow': 'Speellijst',
    'players.existingPlayers': 'Bestaande spelers',
    'players.name': 'Naam',
    'players.username': 'Gebruikersnaam',
    'players.hcp': 'Handicap',
    'players.role': 'Rol',
    'players.photoUpload': 'Foto uploaden voor geselecteerde speler',
    'players.active': 'Actief',
    'players.player': 'Speler',
    'players.admin': 'Speler + beheerder',
    'players.newPassword': 'Nieuw wachtwoord (leeg laten om huidige te behouden)',

    // Courses
    'courses.eyebrow': 'Baanarchitect',
    'courses.createTitle': 'Baan aanmaken',
    'courses.save': 'Baan opslaan',
    'courses.update': 'Baan bijwerken',
    'courses.delete': 'Baan verwijderen',
    'courses.deleteConfirm': 'Deze baan verwijderen? Dit kan niet ongedaan worden gemaakt.',
    'courses.updated': 'Baan bijgewerkt',
    'courses.libraryEyebrow': 'Bibliotheek',
    'courses.libraryTitle': 'Geconfigureerde banen',
    'courses.editingEyebrow': 'Bewerken',
    'courses.hole': 'Hole',
    'courses.name': 'Baannaam',
    'courses.slope': 'Slope rating',
    'courses.rating': 'Course rating',
    'courses.holePar': 'Par',
    'courses.holeStrokeIndex': 'Slagindex',
    'courses.holeDistance': 'Afstand (m)',
    'courses.holeCount': 'Aantal holes',
    'courses.nineHoles': '9 holes',
    'courses.eighteenHoles': '18 holes',
    'courses.holeImageNone': 'Nog geen afbeelding',
    'courses.holeImageUpload': 'Afbeelding uploaden',
    'courses.holeImageReplace': 'Afbeelding vervangen',
    'courses.holeImageRemove': 'Verwijderen',
    'courses.holeImageSaveFirst': 'Sla de baan eerst op om afbeeldingen te uploaden',

    // Appearance
    'appearance.eyebrow': 'Vormgeving',
    'appearance.title': 'Achtergrondafbeeldingen',

    // Tournaments / Events
    'tournaments.eyebrow': 'Event beheer',
    'tournaments.workingEyebrow': 'Huidig event',
    'tournaments.createTitle': 'Toernooi aanmaken',
    'tournaments.create': 'Event aanmaken',
    'tournaments.name': 'Evenementnaam',
    'tournaments.date': 'Datum',
    'tournaments.rosterEyebrow': 'Speellijst',
    'tournaments.rosterTitle': 'Spelers toewijzen',
    'tournaments.saveRoster': 'Speellijst opslaan',
    'tournaments.rosterSaved': 'Speellijst opgeslagen',
    'tournaments.close': 'Toernooi afsluiten',
    'tournaments.closing': 'Afsluiten…',
    'tournaments.closed': 'Toernooi afgesloten',
    'tournaments.closeConfirm': '"{name}" afsluiten? Alle rondes worden vergrendeld en niemand kan nog scores wijzigen.',
    'tournaments.closeMissing': 'Nog niet alle scores zijn ingevuld: {missing}. Toch afsluiten?',
    'tournaments.winnerStableford': 'Winnaar Stableford',
    'tournaments.winnerBonus': 'Winnaar inclusief bonus',
    'tournaments.reopenHint': 'Toch iets corrigeren? Ontgrendel de ronde via Rondes.',
    'leaderboard.winner': 'Winnaar',
    'leaderboard.sharedWinners': 'Gedeelde winnaars',

    // Rounds
    'rounds.eyebrow': 'Ronde beheer',
    'rounds.controlEyebrow': 'Beheer',
    'rounds.createTitle': 'Ronde aanmaken',
    'rounds.create': 'Ronde aanmaken',
    'rounds.title': 'Rondes',
    'rounds.selectTournament': 'Toernooi',
    'rounds.selectCourse': 'Baan',
    'rounds.round': 'Ronde',
    'rounds.lock': 'Ronde vergrendelen',
    'rounds.locked': 'Vergrendeld',
    'rounds.unlock': 'Ronde ontgrendelen',

    // Score entry
    'score.eyebrow': 'Score invoer',
    'score.noActiveRound': 'Geen actieve ronde',
    'score.enterScores': 'Voer je scores in',
    'score.hole': 'Hole',
    'score.par': 'Par',
    'score.si': 'S.I.',
    'score.gross': 'Bruto',
    'score.net': 'Netto',
    'score.stableford': 'Stableford',
    'score.official': 'Stableford',
    'score.bonus': 'Bonus',
    'score.adj': 'Aangepast',
    'score.scoreLabel': 'Score',
    'score.stb': 'STB',
    'score.previous': 'Vorige',
    'score.next': 'Volgende',
    'score.saveAndContinue': 'Opslaan en doorgaan',
    'score.loading': 'Holegegevens laden…',
    'score.roundLocked': 'Ronde gesloten',
    'score.pendingOne': '1 score wacht op verbinding en wordt automatisch verstuurd.',
    'score.pendingMany': '{count} scores wachten op verbinding en worden automatisch verstuurd.',
    'score.pendingMark': 'Nog niet verstuurd',
    'score.saving': 'Opslaan…',
    'score.roundTracker': 'Ronde tracker',
    'score.roundTrackerTitle': 'Spelers in jouw ronde',
    'score.roundTrackerLive': 'Live',
    'score.roundTrackerLoading': 'Bijwerken…',
    'score.roundTrackerOffline': 'Offline',
    'score.roundTrackerEmpty': 'Nog geen andere spelers in deze ronde.',

    // Gallery
    'gallery.eyebrow': 'Event galerij',
    'gallery.title': "Foto's en video's",
    'gallery.subtitle': 'Momenten van spelers op de baan, verzameld terwijl ze gebeuren.',
    'gallery.openCameraUpload': 'Foto of video toevoegen',
    'gallery.openCameraForHole': 'Camera openen voor deze hole',
    'gallery.filters': 'Galerijfilters',
    'gallery.allRounds': 'Alle rondes',
    'gallery.all': 'Alles',
    'gallery.photos': "Foto's",
    'gallery.videos': "Video's",
    'gallery.loading': 'Galerij laden…',
    'gallery.emptyTitle': 'Nog geen media',
    'gallery.emptySubtitle': 'De eerste upload verschijnt hier voor iedere ingelogde speler.',
    'gallery.itemBy': 'Galerij-item van',
    'gallery.video': 'Video',
    'gallery.likes': 'likes',
    'gallery.media': 'Galerijmedia',
    'gallery.deleteMedia': 'Media verwijderen',
    'gallery.like': 'Liken',
    'gallery.unlike': 'Like verwijderen',
    'gallery.delete': 'Verwijderen',
    'gallery.addComment': 'Reactie toevoegen',
    'gallery.post': 'Plaatsen',
    'gallery.addToGallery': 'Toevoegen aan galerij',
    'gallery.cancel': 'Annuleren',
    'gallery.uploading': 'Uploaden…',
    'gallery.publish': 'Publiceren',
    'gallery.uploadFailed': 'Upload mislukt',
    'gallery.camera': 'Camera',
    'gallery.chooseFile': 'Bestand kiezen',
    'gallery.hole': 'Hole',
    'gallery.roundMoment': 'Rondemoment',
    'gallery.caption': 'Bijschrift',
    'gallery.optionalCaption': 'Optioneel bijschrift',
    'gallery.loadError': 'Kan galerij niet laden',

    // Leaderboard
    'leaderboard.currentLeader': 'Huidige leider',
    'leaderboard.currentNumber1': 'Huidig nummer één',
    'leaderboard.progressTitle': 'Progressie Stableford — Top 3',
    'leaderboard.progressLoading': 'Laden…',
    'leaderboard.progressError': 'Kan gegevens niet laden',
    'leaderboard.progressNoData': 'Nog geen gegevens',
    'leaderboard.progressXAxis': 'Holes',
    'leaderboard.progressYAxis': 'STB',
    'leaderboard.scoreboard': 'Scorebord',
    'leaderboard.scoreboardPerRound': 'Scorebord — Stableford punten per ronde',
    'leaderboard.roundLeaderboard': 'Ronde ranglijst',
    'leaderboard.tournamentLeaderboard': 'Toernooi ranglijst',
    'leaderboard.subtitle': 'Officiële Stableford-standen en bonus-gecorrigeerde ranglijst.',
    'leaderboard.player': 'Speler',
    'leaderboard.total': 'Totaal',
    'leaderboard.loading': 'Scorebord laden…',
    'leaderboard.loadError': 'Kon scorebordgegevens niet laden.',
    'leaderboard.holesLogged': 'holes',
    'leaderboard.selectEvent': 'Selecteer evenement',
    'leaderboard.noTournaments': 'Nog geen toernooien geconfigureerd',
    'leaderboard.selectToView': 'Selecteer een toernooi hierboven om de ranglijst te bekijken.',
    'leaderboard.noRoundsYet': 'Nog geen rondes aangemaakt voor dit toernooi.',
    'leaderboard.noPlayersYet': 'Nog geen spelers toegewezen aan dit toernooi.',
    'leaderboard.official': 'STB',
    'leaderboard.bonus': 'Bonus',
    'leaderboard.bonusAdj': 'Bonus Tot.',
    'leaderboard.net': 'Netto',
    'leaderboard.gross': 'Bruto',

    // Bonuses
    'bonuses.eyebrow': 'Gewonnen bonuspunten',
    'bonuses.title': 'Ontgrendelde bonusregels',

    // Achievements
    'achievements.eyebrow': 'Uitzonderlijke momenten',
    'achievements.title': 'Prestatiegeschiedenis',

    // Bonus rules
    'bonusRules.eyebrow': 'Geheime zijspelen',
    'bonusRules.createTitle': 'Bonusregel aanmaken',
    'bonusRules.save': 'Bonusregel opslaan',
    'bonusRules.scopeRound': 'Ronde bereik',
    'bonusRules.scopeTournament': 'Toernooi bereik',
    'bonusRules.selectScope': 'Bereik selecteren',

    // Achievement rules
    'achievementRules.eyebrow': 'Uitzonderlijke events',
    'achievementRules.createTitle': 'Prestatieregel aanmaken',
    'achievementRules.save': 'Prestatieregel opslaan',
    'achievementRules.scopeRound': 'Ronde bereik',
    'achievementRules.scopeTournament': 'Toernooi bereik',
    'achievementRules.selectScope': 'Bereik selecteren',
    'achievementRules.iconStar': 'Ster',
    'achievementRules.iconAce': 'Aas',
    'achievementRules.iconFlame': 'Vlam',
    'achievementRules.iconTrophy': 'Trofee',

    // Notifications
    'notifications.eyebrow': 'Berichtencentrum',
    'notifications.title': 'Pushmelding',
    'notifications.centreEyebrow': 'Meldingscentrum',
    'notifications.centreTitle': 'Berichten en evenementwaarschuwingen',
    'notifications.priorityLow': 'Laag',
    'notifications.priorityNormal': 'Normaal',
    'notifications.priorityHigh': 'Hoog',
    'notifications.targetAll': 'Alle gebruikers',
    'notifications.targetIndividual': 'Één speler',
    'notifications.targetRound': 'Ronde speellijst',
    'notifications.targetTournament': 'Toernooi speellijst',
    'notifications.selectPlayer': 'Speler selecteren',

    // Validation Errors
    'validation.required': 'Dit veld is verplicht',
    'validation.invalidEmail': 'Ongeldig e-mailadres',
    'validation.passwordTooShort': 'Wachtwoord moet minstens 8 tekens zijn',
    'validation.emailInUse': 'E-mailadres is al in gebruik',
    'validation.usernameInUse': 'Gebruikersnaam is al bezet',
    'validation.invalidCredentials': 'Ongeldige inloggegevens',

    // Form Errors
    'error.failedToCreate': 'Kan speler niet aanmaken',
    'error.failedToUpdate': 'Kan speler niet bijwerken',
    'error.photoUploadFailed': 'Fotoupload mislukt',
  },
};

let currentLanguage: Language = 'nl';

export function setLanguage(lang: Language) {
  currentLanguage = lang;
  localStorage.setItem('language', lang);
}

export function getLanguage(): Language {
  const saved = localStorage.getItem('language') as Language | null;
  return saved || 'nl';
}

export function initLanguage() {
  const lang = getLanguage();
  currentLanguage = lang;
  return lang;
}

export function t(key: string, defaultValue?: string): string {
  const langTranslations = translations[currentLanguage] as Record<string, string>;
  let value = langTranslations[key];

  if (!value) {
    value = translations.en[key as keyof typeof translations.en];
  }

  return value || defaultValue || key;
}

export function parseErrorMessage(error: unknown): string {
  if (error instanceof Error) {
    const message = error.message.toLowerCase();

    if (message.includes('email') && message.includes('already')) {
      return t('validation.emailInUse');
    }
    if (message.includes('username') && message.includes('already')) {
      return t('validation.usernameInUse');
    }
    if (message.includes('email')) {
      return t('validation.invalidEmail');
    }
    if (message.includes('password') && (message.includes('short') || message.includes('least') || message.includes('length'))) {
      return t('validation.passwordTooShort');
    }
    if (message.includes('credentials')) {
      return t('validation.invalidCredentials');
    }
    if (message.includes('required')) {
      return t('validation.required');
    }

    return error.message;
  }
  return t('error.failedToCreate');
}
