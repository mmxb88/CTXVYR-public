"""Live owner admission for the independent browser session."""
from catalog import account_id
def account_status(vault,account):
    with vault.session() as cat:
        with cat.transaction() as db:
            row=db.execute("SELECT enabled FROM accounts WHERE id=?",(account_id(account),)).fetchone()
            if row is None:return "unknown"
            return "active" if row["enabled"]==1 else "disabled"
