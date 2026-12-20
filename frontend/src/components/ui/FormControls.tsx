import React from "react";

interface InputProps extends React.InputHTMLAttributes<HTMLInputElement> {
  leftIcon?: React.ReactNode;
}

export const Input: React.FC<InputProps> = ({ leftIcon, className = "", ...props }) => (
  <div className="relative flex items-center">
    {leftIcon && (
      <span className="pointer-events-none absolute left-3 text-ink-muted" aria-hidden="true">
        {leftIcon}
      </span>
    )}
    <input
      className={`h-9 w-full rounded-control border border-line-strong bg-surface text-sm text-ink placeholder:text-ink-muted transition-colors duration-150 hover:border-ink-muted focus:border-accent focus:outline-none focus:ring-2 focus:ring-accent/20 disabled:cursor-not-allowed disabled:bg-surface-subtle ${
        leftIcon ? "pl-9 pr-3" : "px-3"
      } ${className}`}
      {...props}
    />
  </div>
);

interface SelectProps extends React.SelectHTMLAttributes<HTMLSelectElement> {}

export const Select: React.FC<SelectProps> = ({ className = "", children, ...props }) => (
  <select
    className={`h-9 rounded-control border border-line-strong bg-surface px-3 text-sm text-ink transition-colors duration-150 hover:border-ink-muted focus:border-accent focus:outline-none focus:ring-2 focus:ring-accent/20 disabled:cursor-not-allowed disabled:bg-surface-subtle ${className}`}
    {...props}
  >
    {children}
  </select>
);

