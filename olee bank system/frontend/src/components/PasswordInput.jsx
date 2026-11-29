import { useState } from "react";

export default function PasswordInput({
  id,
  name,
  value,
  onChange,
  disabled,
  autoComplete,
  required,
  className = "input input-bordered w-full pr-20",
  "aria-invalid": ariaInvalid,
  "aria-describedby": ariaDescribedBy,
}) {
  const [visible, setVisible] = useState(false);

  return (
    <div className="relative">
      <input
        id={id}
        name={name}
        type={visible ? "text" : "password"}
        className={className}
        autoComplete={autoComplete}
        value={value}
        onChange={onChange}
        disabled={disabled}
        required={required}
        aria-invalid={ariaInvalid}
        aria-describedby={ariaDescribedBy}
      />
      <button
        type="button"
        className="btn btn-ghost btn-xs absolute right-2 top-1/2 -translate-y-1/2"
        onClick={() => setVisible((current) => !current)}
        aria-pressed={visible}
        aria-label={visible ? "Hide password" : "Show password"}
        disabled={disabled}
      >
        {visible ? "Hide" : "Show"}
      </button>
    </div>
  );
}
