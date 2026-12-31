# Password reset (agreed spec)
1. POST /reset/request {email} always answers 200 with the same message, whether or not the email exists.
2. A reset token is random (at least 128 bits) and stored only as a hash.
3. Tokens expire after 30 minutes and work once.
4. POST /reset/confirm {token, password} rejects passwords shorter than 12 characters.
5. After a reset, all existing sessions for that user are signed out.
6. Requests are rate limited to 5 per hour per email.
