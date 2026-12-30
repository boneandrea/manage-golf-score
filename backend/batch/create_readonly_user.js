// Run from an authenticated mongosh session with user administration privileges.
{
  const databaseName = "score";
  const username = "staging_copy_reader";
  const password = process.env.STAGING_COPY_READER_PASSWORD ?? passwordPrompt();

  if (!password) {
    throw new Error("A password is required.");
  }
  if (/[^\x21-\x7e]/.test(password)) {
    throw new Error("Use printable ASCII without spaces, or set STAGING_COPY_READER_PASSWORD before starting mongosh.");
  }

  db.getSiblingDB(databaseName).createUser({
    user: username,
    pwd: password,
    roles: [{ role: "read", db: databaseName }],
  });
}
