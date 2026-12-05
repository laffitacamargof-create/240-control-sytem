-- Login resolves credentials by username, so active usernames must be globally unique.
create unique index if not exists cs240_user_credentials_active_username_lower_uq
on cs240_private.user_credentials (lower(username))
where active=true;
