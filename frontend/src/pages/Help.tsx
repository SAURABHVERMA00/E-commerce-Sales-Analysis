import { useMemo, useState, type ReactNode } from "react";

import { ArrowRight, Search, SearchX, X } from "lucide-react";
import { Link } from "react-router-dom";

import { Card } from "../components/ui/Card";
import { HELP_CATEGORIES, localizedTopics, type HelpTopic } from "../content/helpTopics";
import { t } from "../i18n";
import { cn } from "../utils/cn";

const ALL = "All topics";
/** The topics in the language of this page load. Categories stay in English and are translated only when shown. */
const TOPICS = localizedTopics();
/** Things people often look for, offered as one-click searches. */
const SUGGESTIONS = ["revenue", "filter", "upload", "returns", "cancelled", "export", "Shopify", "average order value"];

/** The Devanagari dot under letters such as फ़ and ज़, which many people leave out when typing. */
const NUKTA = "\u093C";

/** Text as it is compared: lower case, one Unicode form, and without the nukta, so “फिल्टर” finds “फ़िल्टर”. */
function fold(text: string): string {
  return text.normalize("NFC").toLowerCase().replaceAll(NUKTA, "");
}

function words(query: string): string[] {
  return fold(query).split(/\s+/).filter(Boolean);
}

function searchText(topic: HelpTopic): string {
  return fold([topic.title, topic.category, t(topic.category), ...topic.body, ...(topic.steps ?? []), ...topic.keywords].join(" "));
}

/** Every typed word must appear somewhere in the topic; a match in the title ranks first. */
function findTopics(query: string, category: string): HelpTopic[] {
  const terms = words(query);
  return TOPICS.filter((topic) => category === ALL || topic.category === category)
    .map((topic, index) => {
      const text = searchText(topic);
      if (!terms.every((term) => text.includes(term))) return null;
      const title = fold(topic.title);
      const keywords = fold(topic.keywords.join(" "));
      const score = terms.reduce((sum, term) => sum + (title.includes(term) ? 3 : keywords.includes(term) ? 2 : 1), 0);
      return { topic, score, index };
    })
    .filter((item) => item !== null)
    .sort((a, b) => b.score - a.score || a.index - b.index)
    .map((item) => item.topic);
}

/** Marks the searched words inside a piece of text. */
function Highlight({ text, terms }: { text: string; terms: string[] }): ReactNode {
  if (terms.length === 0) return text;
  // The terms have no nukta (see fold), so one is allowed after every letter to mark “फ़िल्टर” for “फिल्टर”.
  const pattern = new RegExp(
    `(${terms
      .map((term) =>
        Array.from(term, (letter) => letter.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")).join(`${NUKTA}?`),
      )
      .join("|")})`,
    "gi",
  );
  return text.split(pattern).map((part, index) =>
    index % 2 === 1 ? (
      <mark key={index} className="rounded-sm bg-brand-100 px-0.5 text-ink">
        {part}
      </mark>
    ) : (
      part
    ),
  );
}

function TopicCard({ topic, terms }: { topic: HelpTopic; terms: string[] }) {
  return (
    <Card id={topic.id} className="scroll-mt-24">
      <article className="px-5 py-5">
        <p className="text-xs font-medium text-brand-700">{t(topic.category)}</p>
        <h3 className="mt-1 text-[15px] font-semibold leading-6 text-ink">
          <Highlight text={topic.title} terms={terms} />
        </h3>
        {topic.body.map((paragraph) => (
          <p key={paragraph} className="mt-2 max-w-3xl text-sm leading-6 text-ink-soft">
            <Highlight text={paragraph} terms={terms} />
          </p>
        ))}
        {topic.steps && (
          <ol className="mt-3 max-w-3xl space-y-1.5">
            {topic.steps.map((step, index) => (
              <li key={step} className="flex gap-3 text-sm leading-6 text-ink-soft">
                <span className="tabular mt-0.5 flex size-5 shrink-0 items-center justify-center rounded-full bg-canvas text-xs font-semibold text-ink">
                  {index + 1}
                </span>
                <span>
                  <Highlight text={step} terms={terms} />
                </span>
              </li>
            ))}
          </ol>
        )}
        {topic.link && (
          <Link to={topic.link.to} className="mt-4 inline-flex items-center gap-1 text-sm font-medium text-brand-700 hover:underline">
            {topic.link.label}
            <ArrowRight className="size-3.5" aria-hidden />
          </Link>
        )}
      </article>
    </Card>
  );
}

export function Help() {
  const [query, setQuery] = useState("");
  const [category, setCategory] = useState<string>(ALL);

  const terms = useMemo(() => words(query), [query]);
  const results = useMemo(() => findTopics(query, category), [query, category]);
  // How many topics each category would show for the words typed, so empty categories are visible before clicking.
  const counts = useMemo(() => {
    const matching = findTopics(query, ALL);
    return Object.fromEntries([[ALL, matching.length], ...HELP_CATEGORIES.map((name) => [name, matching.filter((topic) => topic.category === name).length])]);
  }, [query]);

  const searching = terms.length > 0;
  const typed = query.trim();
  // Whole sentences for each case, because the word order differs between languages.
  let found: string;
  if (results.length === 0) found = t("No topic found.");
  else if (results.length === 1) {
    if (searching && category !== ALL) found = t("1 topic for “{query}” in {category}", { query: typed, category: t(category) });
    else if (searching) found = t("1 topic for “{query}”", { query: typed });
    else if (category !== ALL) found = t("1 topic in {category}", { category: t(category) });
    else found = t("1 topic");
  } else {
    const count = results.length;
    if (searching && category !== ALL) found = t("{count} topics for “{query}” in {category}", { count, query: typed, category: t(category) });
    else if (searching) found = t("{count} topics for “{query}”", { count, query: typed });
    else if (category !== ALL) found = t("{count} topics in {category}", { count, category: t(category) });
    else found = t("{count} topics", { count });
  }
  const grouped = HELP_CATEGORIES.map((name) => ({ name, topics: results.filter((topic) => topic.category === name) })).filter(
    (group) => group.topics.length > 0,
  );

  return (
    <>
      <Card>
        <div className="px-5 py-6">
          <h2 className="text-base font-semibold text-ink">{t("What would you like to understand?")}</h2>
          <p className="mt-0.5 max-w-3xl text-[13px] leading-5 text-ink-soft">
            {t(
              "Type a word you saw on a page, such as “net revenue” or “sync”, or pick a subject below. Every feature of this website is explained here in simple words.",
            )}
          </p>
          <div className="relative mt-4 max-w-2xl">
            <Search className="pointer-events-none absolute left-3.5 top-1/2 size-4.5 -translate-y-1/2 text-ink-faint" aria-hidden />
            <input
              type="search"
              autoFocus
              value={query}
              onChange={(event) => setQuery(event.target.value)}
              placeholder={t("Search the guide…")}
              aria-label={t("Search the guide")}
              className="h-11 w-full rounded-xl border border-line-strong bg-surface pl-10 pr-10 text-sm text-ink placeholder:text-ink-faint [&::-webkit-search-cancel-button]:hidden"
            />
            {query && (
              <button
                type="button"
                onClick={() => setQuery("")}
                className="absolute right-2.5 top-1/2 -translate-y-1/2 rounded-md p-1.5 text-ink-faint hover:bg-canvas hover:text-ink"
                aria-label={t("Clear the search")}
              >
                <X className="size-4" aria-hidden />
              </button>
            )}
          </div>
          <div className="mt-3 flex flex-wrap items-center gap-2 text-[13px] text-ink-soft">
            <span>{t("Try:")}</span>
            {SUGGESTIONS.map((word) => (
              <button
                key={word}
                type="button"
                onClick={() => {
                  setQuery(t(word));
                  setCategory(ALL);
                }}
                className="rounded-full border border-line px-2.5 py-0.5 text-ink-soft transition-colors hover:bg-canvas hover:text-ink"
              >
                {t(word)}
              </button>
            ))}
          </div>
        </div>
      </Card>

      <div className="flex flex-wrap gap-2" role="group" aria-label={t("Subjects")}>
        {[ALL, ...HELP_CATEGORIES].map((name) => {
          const active = name === category;
          return (
            <button
              key={name}
              type="button"
              aria-pressed={active}
              disabled={counts[name] === 0 && !active}
              onClick={() => setCategory(name)}
              className={cn(
                "rounded-full border px-3 py-1.5 text-[13px] font-medium transition-colors disabled:cursor-not-allowed disabled:opacity-40",
                active ? "border-brand-600 bg-brand-600 text-white" : "border-line-strong bg-surface text-ink hover:bg-canvas",
              )}
            >
              {t(name)}
              <span className={cn("tabular ml-1.5 text-xs", active ? "text-white/80" : "text-ink-faint")}>{counts[name]}</span>
            </button>
          );
        })}
      </div>

      <p className="text-[13px] text-ink-soft" role="status">
        {found}
      </p>

      {results.length === 0 && (
        <Card>
          <div className="flex flex-col items-center px-6 py-12 text-center">
            <span className="flex size-10 items-center justify-center rounded-full bg-canvas text-ink-soft">
              <SearchX className="size-5" aria-hidden />
            </span>
            <p className="mt-3 text-sm font-medium text-ink">
              {category !== ALL
                ? t("Nothing matches “{query}” in {category}", { query: typed, category: t(category) })
                : t("Nothing matches “{query}”", { query: typed })}
            </p>
            <p className="mt-1 max-w-md text-[13px] leading-5 text-ink-soft">
              {t("Try one shorter word, for example “return” instead of “returned orders”, or look through all subjects.")}
            </p>
            <button
              type="button"
              onClick={() => {
                setQuery("");
                setCategory(ALL);
              }}
              className="mt-4 text-sm font-medium text-brand-700 hover:underline"
            >
              {t("Show all topics")}
            </button>
          </div>
        </Card>
      )}

      {/* While searching, the best matches come first; otherwise topics are grouped by subject. */}
      {searching
        ? results.map((topic) => <TopicCard key={topic.id} topic={topic} terms={terms} />)
        : grouped.map((group) => (
            <section key={group.name} className="space-y-4" aria-label={t(group.name)}>
              <h2 className="pt-2 text-base font-semibold text-ink">{t(group.name)}</h2>
              <div className="grid grid-cols-1 gap-4 xl:grid-cols-2">
                {group.topics.map((topic) => (
                  <TopicCard key={topic.id} topic={topic} terms={terms} />
                ))}
              </div>
            </section>
          ))}
    </>
  );
}
