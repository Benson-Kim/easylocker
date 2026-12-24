/**
 * Role
 * In order of precedence: the first role a person holds is the one history records.
 */
export type Role =
  | "system_admin"
  | "operations"
  | "support"
  | "finance"
  | "maintenance"
  | "seller_admin"
  | "seller_staff"
  | "carrier_dispatcher"
  | "rider"
  | "point_staff";

/**
 * Permission
 * Everything a person can be allowed to do. A feature adds its own here, and identity says
 * which roles hold it. Clients receive these values and build their menus from them.
 */
export type Permission =
  | "audit.read"
  | "cases.read"
  | "claims.read"
  | "compliance.read"
  | "contracts.read"
  | "custody_exceptions.read"
  | "dashboard.read"
  | "invoices.read"
  | "locations.read"
  | "manifests.dispatch"
  | "manifests.read"
  | "notifications.read"
  | "organisations.read"
  | "organisations.register"
  | "organisations.update"
  | "parcels.book"
  | "parcels.read"
  | "payments.read"
  | "recipients.read"
  | "refunds.read"
  | "riders.read"
  | "seller_money.read"
  | "settings.read"
  | "staff.manage"
  | "statements.read"
  | "users.manage"
  | "users.read"
  | "vehicles.read";

/** OrganisationStatus */
export type OrganisationStatus = "pending" | "active" | "suspended" | "closed";

/** OrganisationKind */
export type OrganisationKind =
  | "operator"
  | "seller"
  | "carrier"
  | "point_host"
  | "site_host";

/** MemberStatus */
export type MemberStatus = "invited" | "active" | "removed";

/** LegalType */
export type LegalType = "individual" | "business";

/** ActorKind */
export type ActorKind =
  | "person"
  | "device"
  | "provider"
  | "system"
  | "anonymous";

/**
 * Clash
 * The record as it is now, for someone whose copy was out of date.
 */
export interface Clash {
  /** Saved At */
  saved_at: string | null;
  saved_by: SavedBy | null;
  /**
   * Values
   * The same shape as reading the record returns.
   */
  values: Record<string, any>;
  /** Version */
  version: number;
}

/** CodeRequestView */
export interface CodeRequestView {
  /**
   * Valid For Seconds
   * How long a code works, if one was sent.
   */
  valid_for_seconds: number;
}

/** ErrorBody */
export interface ErrorBody {
  error: ErrorDetail;
}

/** ErrorDetail */
export interface ErrorDetail {
  /** Sent with the code stale_version. */
  clash?: Clash | null;
  /** Code */
  code: string;
  /**
   * Fields
   * @default []
   */
  fields?: FieldProblem[];
  /**
   * Given By Role
   * Sent with the code missing_permission: the role that can give access.
   */
  given_by_role?: string | null;
  /** Message */
  message: string;
  /**
   * Reference
   * What to quote to support: two groups of four, such as E9TR 4K7M.
   */
  reference: string;
}

/** FieldProblem */
export interface FieldProblem {
  /** Kind */
  kind: string;
  /** Location */
  location: (string | number)[];
  /** Message */
  message: string;
}

/** HeldOrganisationView */
export interface HeldOrganisationView {
  /**
   * Id
   * @format uuid
   */
  id: string;
  kind: OrganisationKind;
  /** Name */
  name: string;
  /**
   * Roles
   * Every role the person holds there.
   */
  roles: Role[];
  /** Status */
  status: string;
}

/** InvitationView */
export interface InvitationView {
  /**
   * Id
   * @format uuid
   */
  id: string;
  /**
   * Organisation Id
   * @format uuid
   */
  organisation_id: string;
  /** Organisation Name */
  organisation_name: string;
  /** In order of precedence: the first role a person holds is the one history records. */
  role: Role;
}

/** MemberItem */
export interface MemberItem {
  /**
   * Created At
   * @format date-time
   */
  created_at: string;
  /**
   * Full Name
   * For an invited person, the name the inviter typed.
   */
  full_name: string;
  /**
   * Id
   * @format uuid
   */
  id: string;
  /** Phone */
  phone: string | null;
  /** In order of precedence: the first role a person holds is the one history records. */
  role: Role;
  status: MemberStatus;
  /**
   * User Id
   * @format uuid
   */
  user_id: string;
  /** Version */
  version: number;
}

/** MemberPageView */
export interface MemberPageView {
  /**
   * As Of
   * @format date-time
   */
  as_of: string;
  /** Items */
  items: MemberItem[];
  /** Next Cursor */
  next_cursor: string | null;
}

/** MemberView */
export interface MemberView {
  /**
   * As Of
   * @format date-time
   */
  as_of: string;
  /**
   * Created At
   * @format date-time
   */
  created_at: string;
  /**
   * Full Name
   * For an invited person, the name the inviter typed.
   */
  full_name: string;
  /**
   * Id
   * @format uuid
   */
  id: string;
  /** Phone */
  phone: string | null;
  /** In order of precedence: the first role a person holds is the one history records. */
  role: Role;
  status: MemberStatus;
  /**
   * User Id
   * @format uuid
   */
  user_id: string;
  /** Version */
  version: number;
}

/** NewMember */
export interface NewMember {
  /**
   * Full Name
   * @minLength 1
   * @maxLength 200
   */
  full_name: string;
  /**
   * Phone
   * @minLength 4
   * @maxLength 32
   */
  phone: string;
  /** In order of precedence: the first role a person holds is the one history records. */
  role: Role;
}

/** NewPasswordSignIn */
export interface NewPasswordSignIn {
  /**
   * Current Password
   * Not needed within 15 minutes of signing in with a code.
   */
  current_password?: string | null;
  /**
   * Email
   * @minLength 3
   * @maxLength 254
   */
  email: string;
  /**
   * New Password
   * @format password
   * @minLength 1
   * @maxLength 128
   */
  new_password: string;
}

/** NewSeller */
export interface NewSeller {
  /** Address */
  address?: string | null;
  /**
   * Country
   * @default "KE"
   * @pattern ^[A-Z]{2}$
   */
  country?: string;
  /** Email */
  email?: string | null;
  legal_type: LegalType;
  /**
   * Name
   * @minLength 1
   * @maxLength 200
   */
  name: string;
  /**
   * Phone
   * @minLength 4
   * @maxLength 32
   */
  phone: string;
  tax_id?: TaxNumber | null;
}

/**
 * OrganisationChanges
 * Fields left out keep their values. Null clears email, address and tax_id.
 */
export interface OrganisationChanges {
  /** Address */
  address?: string | null;
  /** Email */
  email?: string | null;
  /** Name */
  name?: string | null;
  /** Phone */
  phone?: string | null;
  tax_id?: TaxNumber | null;
  /**
   * Version
   * @min 1
   * @max 2147483646
   */
  version: number;
}

/** OrganisationChoice */
export interface OrganisationChoice {
  /**
   * Organisation Id
   * @format uuid
   */
  organisation_id: string;
}

/** OrganisationView */
export interface OrganisationView {
  /** Address */
  address: string | null;
  /**
   * As Of
   * @format date-time
   */
  as_of: string;
  /** Code */
  code: string;
  /** Country */
  country: string;
  /**
   * Created At
   * @format date-time
   */
  created_at: string;
  /** Email */
  email: string | null;
  /**
   * Id
   * @format uuid
   */
  id: string;
  kind: OrganisationKind;
  /** Kyc Level */
  kyc_level: number;
  legal_type: LegalType;
  /** Name */
  name: string;
  /** Phone */
  phone: string;
  status: OrganisationStatus;
  /**
   * Tax Id Masked
   * The last characters only.
   */
  tax_id_masked: string | null;
  /**
   * Updated At
   * @format date-time
   */
  updated_at: string;
  /** Version */
  version: number;
}

/** PersonView */
export interface PersonView {
  /** Email */
  email: string | null;
  /** Full Name */
  full_name: string;
  /** Has Password */
  has_password: boolean;
  /**
   * Id
   * @format uuid
   */
  id: string;
  /** Phone */
  phone: string | null;
}

/** Removal */
export interface Removal {
  /**
   * Version
   * @min 1
   * @max 2147483646
   */
  version: number;
}

/** RoleChange */
export interface RoleChange {
  /** In order of precedence: the first role a person holds is the one history records. */
  role: Role;
  /**
   * Version
   * @min 1
   * @max 2147483646
   */
  version: number;
}

/**
 * SavedBy
 * Who saved a record, without a name: the reader may work for another organisation.
 */
export interface SavedBy {
  kind: ActorKind;
  /** Organisation Id */
  organisation_id: string | null;
  /** Role */
  role: string | null;
}

/** SentCode */
export interface SentCode {
  /**
   * Code
   * @format password
   * @minLength 6
   * @maxLength 6
   */
  code: string;
  /**
   * Phone
   * @minLength 4
   * @maxLength 32
   */
  phone: string;
}

/** SentPassword */
export interface SentPassword {
  /**
   * Email
   * @minLength 3
   * @maxLength 254
   */
  email: string;
  /**
   * Password
   * @format password
   * @minLength 1
   * @maxLength 128
   */
  password: string;
}

/** SentPhone */
export interface SentPhone {
  /**
   * Phone
   * @minLength 4
   * @maxLength 32
   */
  phone: string;
}

/** SessionView */
export interface SessionView {
  /** Active Organisation Id */
  active_organisation_id: string | null;
  /**
   * As Of
   * @format date-time
   */
  as_of: string;
  /**
   * Expires At
   * @format date-time
   */
  expires_at: string;
  /** Invitations */
  invitations: InvitationView[];
  /** Organisations */
  organisations: HeldOrganisationView[];
  /**
   * Permissions
   * What the person may do in the active organisation. Build menus from this.
   */
  permissions: Permission[];
  person: PersonView;
}

/** SignInView */
export interface SignInView {
  /**
   * Expires At
   * @format date-time
   */
  expires_at: string;
  /**
   * Sign In Id
   * @format uuid
   */
  sign_in_id: string;
  /**
   * Token
   * Send it as a bearer token. It is shown only here.
   */
  token: string;
}

/** SignInsEnded */
export interface SignInsEnded {
  /** Sign Ins Ended */
  sign_ins_ended: number;
}

/** TaxNumber */
export interface TaxNumber {
  /** Kind */
  kind: "KRA_PIN" | "BUSINESS_REGISTRATION" | "CNP" | "CUI";
  /**
   * Value
   * @format password
   * @minLength 1
   * @maxLength 30
   */
  value: string;
}

export namespace Account {
  /**
   * @description Every sign-in ends, this one included. Sign in again with the new password.
   * @tags account
   * @name SetPasswordSignInAccountPasswordSignInPut
   * @summary Set Password Sign In
   * @request PUT:/account/password-sign-in
   * @secure
   */
  export namespace SetPasswordSignInAccountPasswordSignInPut {
    export type RequestParams = {};
    export type RequestQuery = {};
    export type RequestBody = NewPasswordSignIn;
    export type RequestHeaders = {
      /**
       * Idempotency-Key
       * @minLength 16
       * @maxLength 128
       * @pattern ^[A-Za-z0-9_-]+$
       */
      "idempotency-key": string;
    };
    export type ResponseBody = SignInsEnded;
  }
}

export namespace Health {
  /**
   * No description
   * @tags health
   * @name LiveHealthLiveGet
   * @summary Live
   * @request GET:/health/live
   */
  export namespace LiveHealthLiveGet {
    export type RequestParams = {};
    export type RequestQuery = {};
    export type RequestBody = never;
    export type RequestHeaders = {};
    export type ResponseBody = Record<string, string>;
  }

  /**
   * No description
   * @tags health
   * @name ReadyHealthReadyGet
   * @summary Ready
   * @request GET:/health/ready
   */
  export namespace ReadyHealthReadyGet {
    export type RequestParams = {};
    export type RequestQuery = {};
    export type RequestBody = never;
    export type RequestHeaders = {};
    export type ResponseBody = Record<string, string>;
  }
}

export namespace Invitations {
  /**
   * No description
   * @tags account
   * @name AcceptInvitationInvitationsInvitationIdAcceptPost
   * @summary Accept Invitation
   * @request POST:/invitations/{invitation_id}/accept
   * @secure
   */
  export namespace AcceptInvitationInvitationsInvitationIdAcceptPost {
    export type RequestParams = {
      /**
       * Invitation Id
       * @format uuid
       */
      invitationId: string;
    };
    export type RequestQuery = {};
    export type RequestBody = never;
    export type RequestHeaders = {
      /**
       * Idempotency-Key
       * @minLength 16
       * @maxLength 128
       * @pattern ^[A-Za-z0-9_-]+$
       */
      "idempotency-key": string;
    };
    export type ResponseBody = MemberView;
  }

  /**
   * No description
   * @tags account
   * @name DeclineInvitationInvitationsInvitationIdDeclinePost
   * @summary Decline Invitation
   * @request POST:/invitations/{invitation_id}/decline
   * @secure
   */
  export namespace DeclineInvitationInvitationsInvitationIdDeclinePost {
    export type RequestParams = {
      /**
       * Invitation Id
       * @format uuid
       */
      invitationId: string;
    };
    export type RequestQuery = {};
    export type RequestBody = never;
    export type RequestHeaders = {
      /**
       * Idempotency-Key
       * @minLength 16
       * @maxLength 128
       * @pattern ^[A-Za-z0-9_-]+$
       */
      "idempotency-key": string;
    };
    export type ResponseBody = MemberView;
  }
}

export namespace Organisations {
  /**
   * @description Whoever registers their own business becomes its administrator. It starts as pending.
   * @tags organisations
   * @name RegisterSellerOrganisationsPost
   * @summary Register Seller
   * @request POST:/organisations
   * @secure
   */
  export namespace RegisterSellerOrganisationsPost {
    export type RequestParams = {};
    export type RequestQuery = {};
    export type RequestBody = NewSeller;
    export type RequestHeaders = {
      /**
       * Idempotency-Key
       * @minLength 16
       * @maxLength 128
       * @pattern ^[A-Za-z0-9_-]+$
       */
      "idempotency-key": string;
    };
    export type ResponseBody = OrganisationView;
  }

  /**
   * No description
   * @tags organisations
   * @name ReadOrganisationOrganisationsOrganisationIdGet
   * @summary Read Organisation
   * @request GET:/organisations/{organisation_id}
   * @secure
   */
  export namespace ReadOrganisationOrganisationsOrganisationIdGet {
    export type RequestParams = {
      /**
       * Organisation Id
       * @format uuid
       */
      organisationId: string;
    };
    export type RequestQuery = {};
    export type RequestBody = never;
    export type RequestHeaders = {};
    export type ResponseBody = OrganisationView;
  }

  /**
   * No description
   * @tags organisations
   * @name ChangeOrganisationOrganisationsOrganisationIdPatch
   * @summary Change Organisation
   * @request PATCH:/organisations/{organisation_id}
   * @secure
   */
  export namespace ChangeOrganisationOrganisationsOrganisationIdPatch {
    export type RequestParams = {
      /**
       * Organisation Id
       * @format uuid
       */
      organisationId: string;
    };
    export type RequestQuery = {};
    export type RequestBody = OrganisationChanges;
    export type RequestHeaders = {
      /**
       * Idempotency-Key
       * @minLength 16
       * @maxLength 128
       * @pattern ^[A-Za-z0-9_-]+$
       */
      "idempotency-key": string;
    };
    export type ResponseBody = OrganisationView;
  }

  /**
   * @description One item for each role a person holds here.
   * @tags members
   * @name ListMembersOrganisationsOrganisationIdMembersGet
   * @summary List Members
   * @request GET:/organisations/{organisation_id}/members
   * @secure
   */
  export namespace ListMembersOrganisationsOrganisationIdMembersGet {
    export type RequestParams = {
      /**
       * Organisation Id
       * @format uuid
       */
      organisationId: string;
    };
    export type RequestQuery = {
      /**
       * Limit
       * @min 1
       * @max 100
       * @default 25
       */
      limit?: number;
      /** Cursor */
      cursor?: string | null;
    };
    export type RequestBody = never;
    export type RequestHeaders = {};
    export type ResponseBody = MemberPageView;
  }

  /**
   * @description Someone new to the organisation must accept. The answer does not say whether the number already had an account.
   * @tags members
   * @name InviteMemberOrganisationsOrganisationIdMembersPost
   * @summary Invite Member
   * @request POST:/organisations/{organisation_id}/members
   * @secure
   */
  export namespace InviteMemberOrganisationsOrganisationIdMembersPost {
    export type RequestParams = {
      /**
       * Organisation Id
       * @format uuid
       */
      organisationId: string;
    };
    export type RequestQuery = {};
    export type RequestBody = NewMember;
    export type RequestHeaders = {
      /**
       * Idempotency-Key
       * @minLength 16
       * @maxLength 128
       * @pattern ^[A-Za-z0-9_-]+$
       */
      "idempotency-key": string;
    };
    export type ResponseBody = MemberView;
  }

  /**
   * No description
   * @tags members
   * @name RemoveMemberOrganisationsOrganisationIdMembersMemberIdRemovePost
   * @summary Remove Member
   * @request POST:/organisations/{organisation_id}/members/{member_id}/remove
   * @secure
   */
  export namespace RemoveMemberOrganisationsOrganisationIdMembersMemberIdRemovePost {
    export type RequestParams = {
      /**
       * Organisation Id
       * @format uuid
       */
      organisationId: string;
      /**
       * Member Id
       * @format uuid
       */
      memberId: string;
    };
    export type RequestQuery = {};
    export type RequestBody = Removal;
    export type RequestHeaders = {
      /**
       * Idempotency-Key
       * @minLength 16
       * @maxLength 128
       * @pattern ^[A-Za-z0-9_-]+$
       */
      "idempotency-key": string;
    };
    export type ResponseBody = MemberView;
  }

  /**
   * @description The answer can carry another id, when the person held the new role here before.
   * @tags members
   * @name ChangeMemberRoleOrganisationsOrganisationIdMembersMemberIdRolePut
   * @summary Change Member Role
   * @request PUT:/organisations/{organisation_id}/members/{member_id}/role
   * @secure
   */
  export namespace ChangeMemberRoleOrganisationsOrganisationIdMembersMemberIdRolePut {
    export type RequestParams = {
      /**
       * Organisation Id
       * @format uuid
       */
      organisationId: string;
      /**
       * Member Id
       * @format uuid
       */
      memberId: string;
    };
    export type RequestQuery = {};
    export type RequestBody = RoleChange;
    export type RequestHeaders = {
      /**
       * Idempotency-Key
       * @minLength 16
       * @maxLength 128
       * @pattern ^[A-Za-z0-9_-]+$
       */
      "idempotency-key": string;
    };
    export type ResponseBody = MemberView;
  }
}

export namespace Session {
  /**
   * No description
   * @tags account
   * @name ReadSessionSessionGet
   * @summary Read Session
   * @request GET:/session
   * @secure
   */
  export namespace ReadSessionSessionGet {
    export type RequestParams = {};
    export type RequestQuery = {};
    export type RequestBody = never;
    export type RequestHeaders = {};
    export type ResponseBody = SessionView;
  }

  /**
   * No description
   * @tags account
   * @name SwitchOrganisationSessionOrganisationPut
   * @summary Switch Organisation
   * @request PUT:/session/organisation
   * @secure
   */
  export namespace SwitchOrganisationSessionOrganisationPut {
    export type RequestParams = {};
    export type RequestQuery = {};
    export type RequestBody = OrganisationChoice;
    export type RequestHeaders = {
      /**
       * Idempotency-Key
       * @minLength 16
       * @maxLength 128
       * @pattern ^[A-Za-z0-9_-]+$
       */
      "idempotency-key": string;
    };
    export type ResponseBody = SessionView;
  }

  /**
   * No description
   * @tags account
   * @name SignOutSessionSignOutPost
   * @summary Sign Out
   * @request POST:/session/sign-out
   * @secure
   */
  export namespace SignOutSessionSignOutPost {
    export type RequestParams = {};
    export type RequestQuery = {};
    export type RequestBody = never;
    export type RequestHeaders = {
      /**
       * Idempotency-Key
       * @minLength 16
       * @maxLength 128
       * @pattern ^[A-Za-z0-9_-]+$
       */
      "idempotency-key": string;
    };
    export type ResponseBody = SignInsEnded;
  }

  /**
   * No description
   * @tags account
   * @name SignOutEverywhereSessionSignOutEverywherePost
   * @summary Sign Out Everywhere
   * @request POST:/session/sign-out-everywhere
   * @secure
   */
  export namespace SignOutEverywhereSessionSignOutEverywherePost {
    export type RequestParams = {};
    export type RequestQuery = {};
    export type RequestBody = never;
    export type RequestHeaders = {
      /**
       * Idempotency-Key
       * @minLength 16
       * @maxLength 128
       * @pattern ^[A-Za-z0-9_-]+$
       */
      "idempotency-key": string;
    };
    export type ResponseBody = SignInsEnded;
  }
}

export namespace SignIn {
  /**
   * No description
   * @tags sign-in
   * @name SignInWithCodeSignInCodePost
   * @summary Sign In With Code
   * @request POST:/sign-in/code
   */
  export namespace SignInWithCodeSignInCodePost {
    export type RequestParams = {};
    export type RequestQuery = {};
    export type RequestBody = SentCode;
    export type RequestHeaders = {
      /**
       * Idempotency-Key
       * @minLength 16
       * @maxLength 128
       * @pattern ^[A-Za-z0-9_-]+$
       */
      "idempotency-key": string;
    };
    export type ResponseBody = SignInView;
  }

  /**
   * @description The answer is the same whether or not the number has an account.
   * @tags sign-in
   * @name RequestSignInCodeSignInCodeRequestsPost
   * @summary Request Sign In Code
   * @request POST:/sign-in/code-requests
   */
  export namespace RequestSignInCodeSignInCodeRequestsPost {
    export type RequestParams = {};
    export type RequestQuery = {};
    export type RequestBody = SentPhone;
    export type RequestHeaders = {
      /**
       * Idempotency-Key
       * @minLength 16
       * @maxLength 128
       * @pattern ^[A-Za-z0-9_-]+$
       */
      "idempotency-key": string;
    };
    export type ResponseBody = CodeRequestView;
  }

  /**
   * No description
   * @tags sign-in
   * @name SignInWithPasswordSignInPasswordPost
   * @summary Sign In With Password
   * @request POST:/sign-in/password
   */
  export namespace SignInWithPasswordSignInPasswordPost {
    export type RequestParams = {};
    export type RequestQuery = {};
    export type RequestBody = SentPassword;
    export type RequestHeaders = {
      /**
       * Idempotency-Key
       * @minLength 16
       * @maxLength 128
       * @pattern ^[A-Za-z0-9_-]+$
       */
      "idempotency-key": string;
    };
    export type ResponseBody = SignInView;
  }
}
