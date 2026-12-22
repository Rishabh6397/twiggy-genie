import { useEffect, useRef, useState } from "react";
import { CloseIcon } from "./Icons.jsx";
import ProfileFields from "./ProfileFields.jsx";

function DrawerForm({ user, onSave, onClose }) {
  const [form, setForm] = useState({
    name: user.name,
    city: user.city,
    address: user.address,
    diet: user.diet,
    allergens: user.allergens,
    budget: user.budget,
  });
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function submit(e) {
    e.preventDefault();
    setBusy(true);
    setError("");
    try {
      await onSave({ ...form, budget: Number(form.budget) || 0 });
      onClose();
    } catch (err) {
      setError(err.message);
      setBusy(false);
    }
  }

  return (
    <form className="drawer-inner" onSubmit={submit}>
      <header className="drawer-head">
        <h2>Edit profile</h2>
        <button type="button" className="icon-btn" onClick={onClose} aria-label="Close">
          <CloseIcon />
        </button>
      </header>

      <div className="drawer-body">
        {error && (
          <div className="notice notice-error" role="alert">
            {error}
          </div>
        )}
        <ProfileFields value={form} onChange={setForm} />
      </div>

      <footer className="drawer-foot">
        <button type="button" className="btn btn-ghost" onClick={onClose} disabled={busy}>
          Cancel
        </button>
        <button className="btn btn-primary" disabled={busy}>
          {busy ? "Saving…" : "Save changes"}
        </button>
      </footer>
    </form>
  );
}

export default function ProfileDrawer({ open, user, onSave, onClose }) {
  const ref = useRef(null);

  useEffect(() => {
    const dialog = ref.current;
    if (!dialog) return;
    if (open && !dialog.open) dialog.showModal();
    if (!open && dialog.open) dialog.close();
  }, [open]);

  return (
    <dialog
      ref={ref}
      className="drawer"
      aria-label="Edit profile"
      onClose={onClose}
      onClick={(e) => e.target === ref.current && onClose()}
    >
      {open && <DrawerForm user={user} onSave={onSave} onClose={onClose} />}
    </dialog>
  );
}
