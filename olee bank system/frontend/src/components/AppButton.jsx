const classNames = {
  primary: "btn btn-primary",
  outline: "btn btn-outline",
  ghost: "btn btn-ghost",
};

export default function AppButton({
  children,
  variant = "primary",
  className = "",
  type = "button",
  ...props
}) {
  return (
    <button type={type} className={`${classNames[variant] ?? classNames.primary} ${className}`.trim()} {...props}>
      {children}
    </button>
  );
}
