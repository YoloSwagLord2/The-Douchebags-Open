import { Link, NavLink, Outlet, useLocation } from "react-router-dom";
import { useAuth } from "../lib/auth";
import { usePopups } from "../lib/popups";
import { useEffect, useState } from "react";
import { api } from "../lib/api";
import type { NavigationTournament } from "../lib/types";
import { Modal } from "./Modal";
import { BonusCelebration } from "./BonusCelebration";
import { LanguageSwitcher } from "./LanguageSwitcher";
import { ThemeSwitcher } from "./ThemeSwitcher";
import { t } from "../lib/i18n";

export function AppShell() {
  const { user, token, logout } = useAuth();
  const { pathname } = useLocation();
  const { queue, dismiss, unreadCount } = usePopups();
  const [navigation, setNavigation] = useState<NavigationTournament[]>([]);

  useEffect(() => {
    if (!token) return;
    api.navigation(token).then(setNavigation).catch(() => undefined);
  }, [token]);

  const currentPopup = queue[0];
  // An admin is a player with extra pages: the admin layout only shows on those pages.
  const isAdmin = user?.role === "admin";
  const inAdminArea = isAdmin && pathname.startsWith("/admin");

  return (
    <div className="app-shell">
      {inAdminArea && (
        <header className="top-hero">
          <div className="top-hero__copy">
            <img className="brand-logo brand-logo--shell" src="/logo.svg" alt="The Douchebags Open" />
            <p className="eyebrow">{t('app.title')}</p>
            <h1 className="visually-hidden">The Douchebags Open · {t('app.title')}</h1>
          </div>
          <div className="top-hero__actions">
            <Link className="button-primary" to="/leaderboard">
              {t('nav.board')}
            </Link>
            <Link className="button-secondary" to="/score">
              {t('score.enterScores')}
            </Link>
            <div className="app-controls">
              <LanguageSwitcher />
              <ThemeSwitcher />
            </div>
            <button className="button-ghost" onClick={logout} type="button">
              {t('app.signOut')}
            </button>
          </div>
        </header>
      )}
      {!inAdminArea && (
        <div className="player-bar">
          <img className="brand-logo brand-logo--bar" src="/logo.svg" alt={t('app.title')} />
          <div className="app-controls">
            <LanguageSwitcher compact />
            <ThemeSwitcher />
          </div>
          {isAdmin && (
            <Link className="button-ghost" to="/admin/players">{t('nav.admin')}</Link>
          )}
          <button className="button-ghost" onClick={logout} type="button">{t('app.signOut')}</button>
        </div>
      )}

      <main className="page-shell">
        <Outlet context={{ navigation }} />
      </main>

      <nav className={`bottom-nav bottom-nav--${inAdminArea ? "admin" : "player"}`}>
        {inAdminArea ? (
          <>
            <NavLink to="/admin/players">{t('nav.players')}</NavLink>
            <NavLink to="/admin/courses">{t('nav.courses')}</NavLink>
            <NavLink to="/admin/tournaments">{t('nav.events')}</NavLink>
            <NavLink to="/admin/rounds">{t('rounds.title')}</NavLink>
            <NavLink to="/admin/bonus-rules">{t('nav.rules')}</NavLink>
            <NavLink to="/admin/notifications">{t('nav.inbox')}</NavLink>
            <NavLink to="/admin/appearance">{t('nav.appearance')}</NavLink>
          </>
        ) : (
          <>
            <NavLink to="/leaderboard">{t('nav.board')}</NavLink>
            <NavLink to="/score">{t('nav.scores')}</NavLink>
            <NavLink to="/gallery">{t('nav.gallery', 'Gallery')}</NavLink>
            <NavLink to="/me/bonuses">{t('nav.bonuses')}</NavLink>
            <NavLink to="/notifications">
              {t('nav.inbox')}
              {unreadCount ? <span className="badge">{unreadCount}</span> : null}
            </NavLink>
          </>
        )}
      </nav>

      <Modal
        open={Boolean(currentPopup)}
        onClose={dismiss}
        tone={currentPopup?.kind === "bonus" ? "celebration" : "default"}
        title={
          currentPopup?.kind === "bonus"
            ? undefined
            : currentPopup?.kind === "achievement"
              ? currentPopup.payload.title
              : currentPopup?.payload.title
        }
        footer={
          currentPopup?.kind === "bonus" ? null : (
            <button className="button-primary" onClick={dismiss} type="button">
              Keep going
            </button>
          )
        }
      >
        {currentPopup?.kind === "bonus" ? (
          <BonusCelebration
            key={currentPopup.payload.bonus_award_id}
            ruleName={currentPopup.payload.rule_name}
            points={currentPopup.payload.points}
            message={currentPopup.payload.message}
            onClose={dismiss}
          />
        ) : currentPopup?.kind === "achievement" ? (
          <div className="achievement-popup">
            <div className={`achievement-icon achievement-icon--${currentPopup.payload.icon}`} />
            <p className="achievement-rule">{currentPopup.payload.rule_name}</p>
            <p>{currentPopup.payload.message}</p>
          </div>
        ) : currentPopup ? (
          <div className="notification-popup">
            <p className="eyebrow">Message</p>
            <p>{currentPopup.payload.body}</p>
          </div>
        ) : null}
      </Modal>
    </div>
  );
}
