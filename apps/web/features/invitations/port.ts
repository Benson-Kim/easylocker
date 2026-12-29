export interface Answer {
  invitationId: string;
  accepts: boolean;
}

export interface NewPassword {
  email: string;
  password: string;
}

/** Every call rejects with ApiFailure. */
export interface InvitationsPort {
  answer: (answer: Answer, key: string) => Promise<unknown>;
  /** Ends every sign-in, this one included. */
  setPassword: (sent: NewPassword, key: string) => Promise<unknown>;
}
