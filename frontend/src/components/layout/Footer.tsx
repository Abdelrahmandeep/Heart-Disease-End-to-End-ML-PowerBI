"use client";

import Link from "next/link";
import { useLocale, useTranslations } from "next-intl";

export default function Footer() {
  const t = useTranslations("footer");
  const tNav = useTranslations("nav");
  const locale = useLocale();

  const currentYear = new Date().getFullYear();

  return (
    <footer className="border-t border-border bg-bg-primary/50 backdrop-blur-sm mt-auto">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-12">
        <div className="grid grid-cols-1 md:grid-cols-3 gap-8">
          {/* Brand */}
          <div>
            <div className="flex items-center gap-2 mb-4">
              <span className="text-2xl">🫀</span>
              <span className="font-bold text-lg gradient-text">
                HeartPredict
              </span>
            </div>
            <p className="text-sm text-text-muted leading-relaxed">
              {t("description")}
            </p>
          </div>

          {/* Quick Links */}
          <div>
            <h3 className="font-semibold text-text-primary mb-4">
              {t("quickLinks")}
            </h3>
            <ul className="space-y-2">
              {[
                { href: `/${locale}`, label: tNav("home") },
                { href: `/${locale}/predict`, label: tNav("predict") },
                { href: `/${locale}/dashboard`, label: tNav("dashboard") },
                { href: `/${locale}/about`, label: tNav("about") },
                { href: `/${locale}/docs`, label: tNav("docs") },
              ].map((link) => (
                <li key={link.href}>
                  <Link
                    href={link.href}
                    className="text-sm text-text-muted hover:text-primary transition-colors"
                  >
                    {link.label}
                  </Link>
                </li>
              ))}
            </ul>
          </div>

          {/* Tech Stack */}
          <div>
            <h3 className="font-semibold text-text-primary mb-4">
              Tech Stack
            </h3>
            <div className="flex flex-wrap gap-2">
              {[
                "Next.js",
                "FastAPI",
                "PostgreSQL",
                "LightGBM",
                "SHAP",
                "Tailwind",
                "Docker",
              ].map((tech) => (
                <span
                  key={tech}
                  className="px-2.5 py-1 text-xs rounded-full border border-border bg-white/5 text-text-secondary"
                >
                  {tech}
                </span>
              ))}
            </div>
          </div>
        </div>

        {/* Bottom */}
        <div className="mt-10 pt-6 border-t border-border flex flex-col sm:flex-row justify-between items-center gap-4">
          <p className="text-xs text-text-muted">
            © {currentYear} HeartPredict. {t("rights")}
          </p>
          <p className="text-xs text-text-muted">{t("madeWith")}</p>
        </div>
      </div>
    </footer>
  );
}
