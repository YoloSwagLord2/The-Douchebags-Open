export type UserRole = "player" | "admin";
export type RoundStatus = "open" | "locked";
export type ScopeType = "round" | "tournament";
export type NotificationType = "admin_message" | "achievement" | "bonus" | "system";
export type NotificationPriority = "low" | "normal" | "high";
export type BonusAnimationPreset = "confetti" | "fireworks" | "spotlight" | "chaos";
export type BonusAwardTiming = "live" | "round_close";
export type BonusRepeatLimit =
  | "every_qualifying_event"
  | "one_batch_until_reset"
  | "once_per_player_until_reset"
  | "once_per_player_per_round";
export type BonusWinnerSelection = "all_matching" | "top_x" | "bottom_x" | "top_half" | "bottom_half";
export type AchievementIconPreset = "star" | "ace" | "flame" | "trophy";
export type GalleryMediaType = "photo" | "video";

export interface UserSummary {
  id: string;
  name: string;
  email: string;
  role: UserRole;
  hcp: number;
  may_edit_pins?: boolean;
  photo_avatar_url?: string | null;
  photo_feature_url?: string | null;
}

export interface AuthResponse {
  access_token: string;
  token_type: "bearer";
  user: UserSummary;
}

export interface NavigationRound {
  id: string;
  round_number: number;
  name?: string | null;
  date: string;
  status: RoundStatus;
  course_name: string;
  /** False for rounds an admin can see but does not play in. */
  is_participant: boolean;
}

export interface NavigationTournament {
  id: string;
  name: string;
  date: string;
  rounds: NavigationRound[];
}

export interface AppearanceResponse {
  login_background_url?: string | null;
  admin_hero_background_url?: string | null;
}

export interface LeaderboardEntry {
  player_id: string;
  player_name: string;
  avatar_url?: string | null;
  feature_photo_url?: string | null;
  holes_played: number;
  gross_strokes: number;
  net_strokes: number;
  official_stableford: number;
  bonus_points: number;
  bonus_adjusted_stableford: number;
  official_position: number;
  bonus_position: number;
}

export interface LeaderboardResponse {
  scope_type: ScopeType;
  tournament: {
    id: string;
    name: string;
    date: string;
  };
  round?: {
    id: string;
    round_number: number;
    name?: string | null;
    date: string;
    status: RoundStatus;
  } | null;
  official_entries: LeaderboardEntry[];
  bonus_entries: LeaderboardEntry[];
}

export interface HoleScorecardResponse {
  hole_id: string;
  hole_number: number;
  par: number;
  stroke_index: number;
  distance: number;
  strokes?: number | null;
  net_strokes?: number | null;
  stableford_points?: number | null;
  handicap_strokes: number;
  image_url?: string | null;
  pin_lat?: number | null;
  pin_lng?: number | null;
}

export interface BonusUnlockResponse {
  bonus_award_id: string;
  bonus_rule_id?: string | null;
  rule_name: string;
  points: number;
  message: string;
  animation_preset: BonusAnimationPreset;
  animation_lottie_url?: string | null;
}

export interface AchievementPopupResponse {
  achievement_event_id: string;
  rule_name: string;
  title: string;
  message: string;
  icon: AchievementIconPreset;
}

export interface NotificationPopupResponse {
  notification_id: string;
  type: NotificationType;
  title: string;
  body: string;
  priority: NotificationPriority;
}

export interface ScorecardResponse {
  round: {
    id: string;
    tournament_id: string;
    tournament_name: string;
    course_id: string;
    course_name: string;
    round_number: number;
    name?: string | null;
    date: string;
    status: RoundStatus;
  };
  player: UserSummary;
  holes: HoleScorecardResponse[];
  totals: {
    gross_strokes: number;
    net_strokes: number;
    official_stableford: number;
    bonus_points: number;
    bonus_adjusted_stableford: number;
    holes_played: number;
  };
  active_bonuses: BonusUnlockResponse[];
  newly_unlocked_bonuses: BonusUnlockResponse[];
  new_achievements: AchievementPopupResponse[];
  new_notifications: NotificationPopupResponse[];
}

export interface BonusAward {
  id: string;
  bonus_rule_id?: string | null;
  player_id: string;
  rule_name: string;
  manual_title?: string | null;
  points_snapshot: number;
  message_snapshot: string;
  animation_preset_snapshot: BonusAnimationPreset;
  animation_lottie_url_snapshot?: string | null;
  awarded_at: string;
  revoked_at?: string | null;
}

export interface AchievementEvent {
  id: string;
  achievement_rule_id: string;
  player_id: string;
  title_snapshot: string;
  message_snapshot: string;
  icon_snapshot: AchievementIconPreset;
  triggered_at: string;
  revoked_at?: string | null;
}

export interface GalleryAuthor {
  id: string;
  name: string;
  photo_avatar_url?: string | null;
}

export interface GalleryMedia {
  id: string;
  uploader: GalleryAuthor;
  round_id: string;
  tournament_id: string;
  tournament_name: string;
  round_name?: string | null;
  round_number: number;
  hole_id?: string | null;
  hole_number?: number | null;
  media_type: GalleryMediaType;
  display_url: string;
  thumbnail_url?: string | null;
  caption?: string | null;
  duration_seconds?: number | null;
  size_bytes: number;
  like_count: number;
  comment_count: number;
  liked_by_me: boolean;
  created_at: string;
}

export interface GalleryMediaPage {
  items: GalleryMedia[];
  total: number;
  limit: number;
  offset: number;
}

export interface GalleryComment {
  id: string;
  media_id: string;
  author: GalleryAuthor;
  body: string;
  created_at: string;
}

export interface NotificationResponse {
  id: string;
  type: NotificationType;
  title: string;
  body: string;
  priority: NotificationPriority;
  created_at: string;
  source_type: string;
  source_id?: string | null;
  recipient?: {
    read_at?: string | null;
    popup_seen_at?: string | null;
    dismissed_at?: string | null;
  } | null;
}

export interface PlayerResponse {
  id: string;
  name: string;
  email: string;
  hcp: number;
  role: UserRole;
  is_active: boolean;
  may_edit_pins: boolean;
  photo_avatar_url?: string | null;
  photo_feature_url?: string | null;
  age?: number | null;
  bio?: string | null;
  signature_move?: string | null;
}

export interface CourseResponse {
  id: string;
  name: string;
  slope_rating: number;
  course_rating: number;
  holes: Array<{
    id: string;
    hole_number: number;
    par: number;
    stroke_index: number;
    distance: number;
    image_url?: string | null;
    pin_lat?: number | null;
    pin_lng?: number | null;
  }>;
}

export interface TournamentResponse {
  id: string;
  name: string;
  date: string;
  player_ids: string[];
}

export interface RoundResponse {
  id: string;
  tournament_id: string;
  course_id: string;
  round_number: number;
  name?: string | null;
  date: string;
  status: RoundStatus;
  locked_at?: string | null;
  player_ids: string[];
}

export interface BonusRuleResponse {
  id: string;
  name: string;
  scope_type: ScopeType;
  tournament_id?: string | null;
  round_id?: string | null;
  points: number;
  winner_message: string;
  definition_jsonb: RuleNode;
  animation_preset: BonusAnimationPreset;
  animation_lottie_url?: string | null;
  award_timing: BonusAwardTiming;
  repeat_limit: BonusRepeatLimit;
  winner_selection: BonusWinnerSelection;
  winner_selection_count?: number | null;
  enabled: boolean;
}

export interface BonusRuleOverviewResponse extends BonusRuleResponse {
  active_awards_count: number;
  latest_awarded_at?: string | null;
  active_awards: BonusRuleAwardSummary[];
}

export interface BonusRuleAwardSummary {
  id: string;
  player_id: string;
  player_name: string;
  points_snapshot: number;
  awarded_at: string;
  message_snapshot: string;
}

export interface AchievementRuleResponse {
  id: string;
  name: string;
  scope_type: ScopeType;
  tournament_id?: string | null;
  round_id?: string | null;
  title_template: string;
  message_template: string;
  definition_jsonb: RuleNode;
  icon_preset: AchievementIconPreset;
  enabled: boolean;
}

export interface RoundSummaryItem {
  id: string;
  round_number: number;
  name?: string | null;
  date: string;
  course_name: string;
  status: RoundStatus;
}

export interface PlayerRoundResult {
  round_id: string;
  holes_played: number;
  stableford: number;
}

export interface TournamentOverviewEntry {
  player_id: string;
  player_name: string;
  avatar_url?: string | null;
  round_results: PlayerRoundResult[];
  total_stableford: number;
  total_holes_played: number;
}

export interface TournamentOverviewResponse {
  tournament_id: string;
  tournament_name: string;
  rounds: RoundSummaryItem[];
  entries: TournamentOverviewEntry[];
}

export type RuleOperator = "eq" | "ne" | "gt" | "gte" | "lt" | "lte" | "in";
export type RuleField =
  | "strokes"
  | "par"
  | "stroke_index"
  | "hole_number"
  | "distance"
  | "gross_to_par"
  | "net_to_par"
  | "stableford_points"
  | "player_hcp"
  | "previous_hole_strokes"
  | "previous_hole_gross_to_par"
  | "previous_hole_net_to_par"
  | "previous_hole_stableford"
  | "round_holes_played"
  | "round_total_strokes"
  | "round_net_strokes"
  | "round_net_par_streak"
  | "round_stableford"
  | "round_stableford_delta_prev"
  | "round_zero_stableford_holes"
  | "round_one_stableford_holes"
  | "round_four_plus_stableford_holes"
  | "round_bogey_holes"
  | "round_par3_stableford"
  | "round_long_hole_stableford"
  | "front_nine_stableford"
  | "back_nine_stableford"
  | "previous_round_stableford"
  | "previous_round_total_strokes"
  | "previous_round_net_strokes"
  | "round_number"
  | "total_rounds"
  | "is_final_round"
  | "tournament_position_before_round"
  | "is_bottom_half_before_round"
  | "is_outside_top3_before_round"
  | "tournament_holes_played"
  | "tournament_total_strokes"
  | "tournament_net_strokes"
  | "tournament_stableford";

export type RuleNode =
  | {
      op: "and" | "or";
      conditions: RuleNode[];
    }
  | {
      field: RuleField;
      operator: RuleOperator;
      value: string | number | Array<string | number>;
    };

export interface PlayerDetail {
  id: string;
  name: string;
  hcp: number;
  age: number | null;
  signature_move: string | null;
  bio: string | null;
  avatar_url: string | null;
  feature_photo_url: string | null;
}
