
"use client";

import { useState, type FormEvent } from "react";
import Link from "next/link";

import DocketLogo from "./DocketLogo";
import PasswordInput from "./PasswordInput";

type FormValues = {
  firstName: string;
  lastName: string;
  email: string;
  password: string;
  confirmPassword: string;
};

type FormErrors = Partial<Record<keyof FormValues, string>>;

interface TextFieldProps {
  id: string;
  label: string;
  placeholder: string;
  type: "text" | "email";
  value: string;
  onChange: (value: string) => void;
  autoComplete: string;
  error?: string;
}

function TextField({
  id,
  label,
  placeholder,
  type,
  value,
  onChange,
  autoComplete,
  error,
}: TextFieldProps) {
  return (
    <div className="min-w-0 space-y-2">
      <label
        htmlFor={id}
        className="block font-sans text-[14px] font-semibold text-[#263e31]"
      >
        {label}
      </label>

      <input
        id={id}
        type={type}
        value={value}
        onChange={(event) => onChange(event.target.value)}
        placeholder={placeholder}
        autoComplete={autoComplete}
        required
        aria-invalid={Boolean(error)}
        aria-describedby={error ? `${id}-error` : undefined}
        className={`h-[48px] w-full rounded-[12px] border bg-white px-4 font-sans text-[16px] text-[#292929] outline-none transition-all placeholder:text-[#99938c] focus:border-[#304633] focus:ring-2 focus:ring-[#304633]/10 ${
          error ? "border-red-500" : "border-[#e1ddd6]"
        }`}
      />

      {error && (
        <p
          id={`${id}-error`}
          role="alert"
          className="text-xs text-red-600"
        >
          {error}
        </p>
      )}
    </div>
  );
}

function ArrowRightIcon() {
  return (
    <svg
      width="17"
      height="17"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="2"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
    >
      <path d="M5 12h14" />
      <path d="m13 5 7 7-7 7" />
    </svg>
  );
}

const initialValues: FormValues = {
  firstName: "",
  lastName: "",
  email: "",
  password: "",
  confirmPassword: "",
};

export default function RegisterForm() {
  const [values, setValues] = useState<FormValues>(initialValues);
  const [errors, setErrors] = useState<FormErrors>({});
  const [notice, setNotice] = useState("");

  function updateField(field: keyof FormValues, value: string) {
    setValues((previous) => ({
      ...previous,
      [field]: value,
    }));

    setErrors((previous) => ({
      ...previous,
      [field]: undefined,
    }));

    setNotice("");
  }

  function validate(): FormErrors {
    const nextErrors: FormErrors = {};

    if (!values.firstName.trim()) {
      nextErrors.firstName = "First name is required.";
    }

    if (!values.lastName.trim()) {
      nextErrors.lastName = "Last name is required.";
    }

    const email = values.email.trim();

    if (!email) {
      nextErrors.email = "Email address is required.";
    } else if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) {
      nextErrors.email = "Please enter a valid email address.";
    }

    if (
      values.password.length < 15 ||
      values.password.length > 128
    ) {
      nextErrors.password =
        "Password must contain between 15 and 128 characters.";
    }

    if (!values.confirmPassword) {
      nextErrors.confirmPassword =
        "Please confirm your password.";
    } else if (values.password !== values.confirmPassword) {
      nextErrors.confirmPassword =
        "Passwords do not match.";
    }

    return nextErrors;
  }

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();

    const validationErrors = validate();

    setErrors(validationErrors);
    setNotice("");

    if (Object.keys(validationErrors).length > 0) {
      return;
    }

    setNotice(
      "Your information is valid. Registration API integration is next."
    );
  }

  return (
    <div className="mx-auto w-full max-w-none lg:max-w-[440px]">

      {/* Mobile Docket logo */}
      <div className="mb-7 flex justify-center lg:hidden">
        <DocketLogo variant="dark" size="lg" />
      </div>

      {/* Heading */}
      <header className="mb-7 text-center lg:text-left">
        <h1 className="font-serif text-[30px] font-bold leading-tight tracking-[-0.035em] text-[#263e31] sm:text-[34px]">
          Create your{" "}
          <span className="text-[#c49a55]">account</span>
        </h1>

        <p className="mt-2 font-sans text-[16px] text-[#827d73]">
          Start your{" "}
          <span className="font-semibold text-[#304633]">Docket</span>{" "}
          journey.
        </p>

        <div className="mx-auto mt-4 h-[2px] w-12 rounded-full bg-[#c49a55] lg:mx-0" />
      </header>

      {/* Registration form */}
      <form
        onSubmit={handleSubmit}
        noValidate
        className="flex flex-col gap-[19px]"
      >
        {/* First and last name */}
        <div className="grid grid-cols-1 gap-[19px] sm:grid-cols-2">
          <TextField
            id="firstName"
            label="First Name"
            placeholder="Enter your first name"
            type="text"
            value={values.firstName}
            onChange={(value) => updateField("firstName", value)}
            autoComplete="given-name"
            error={errors.firstName}
          />

          <TextField
            id="lastName"
            label="Last Name"
            placeholder="Enter your last name"
            type="text"
            value={values.lastName}
            onChange={(value) => updateField("lastName", value)}
            autoComplete="family-name"
            error={errors.lastName}
          />
        </div>

        {/* Email */}
        <TextField
          id="email"
          label="Email"
          placeholder="Enter your email"
          type="email"
          value={values.email}
          onChange={(value) => updateField("email", value)}
          autoComplete="email"
          error={errors.email}
        />

        {/* Password */}
        <PasswordInput
          id="password"
          label="Password"
          placeholder="Create a password"
          value={values.password}
          onChange={(value) => updateField("password", value)}
          error={errors.password}
        />

        {/* Confirm password */}
        <PasswordInput
          id="confirmPassword"
          label="Confirm Password"
          placeholder="Confirm your password"
          value={values.confirmPassword}
          onChange={(value) =>
            updateField("confirmPassword", value)
          }
          error={errors.confirmPassword}
        />

        {/* Create account */}
        <button
          type="submit"
          className="mt-1 flex h-[48px] w-full items-center justify-center gap-2 rounded-[11px] bg-[#304633] px-6 font-sans text-[15px] font-semibold text-white transition-all duration-200 hover:bg-[#24392a] active:scale-[0.99] focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-[#304633]"
        >
          Create account
          <ArrowRightIcon />
        </button>

        {notice && (
          <p
            role="status"
            aria-live="polite"
            className="text-center text-sm text-[#304633]"
          >
            {notice}
          </p>
        )}
      </form>

      {/* Sign in */}
      <p className="mt-7 text-center font-sans text-[14px] text-[#827d73]">
        Already have an account?{" "}
        <Link
          href="/login"
          className="font-semibold text-[#304633] hover:text-[#c49a55]"
        >
          Sign in
        </Link>
      </p>
    </div>
  );
}
