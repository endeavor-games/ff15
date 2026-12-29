export const title = "Privacy";
export const heading = "Privacy policy";
export const updated = "December 28, 2026";

export default function Privacy() {
  return (
    <>
      <section>
        <h2>1. No collection of personal data</h2>
        <p>
          FF15 deeply respects your privacy. We do not require an email address, a name or an account to play. No
          personally identifiable information (PII) is collected, transmitted or sold by our servers.
        </p>
      </section>
      <section>
        <h2>2. No ads or third-party trackers</h2>
        <p>
          Our platform contains no ad networks (AdSense, etc.), third-party behavioral tracking cookies, social media
          pixels or invasive telemetry tools. Your browsing and simulations are free of advertising.
        </p>
      </section>
      <section>
        <h2>3. Local storage</h2>
        <p>
          We use your own browser&apos;s local storage (<em>localStorage</em>) only for the strict operational purposes
          of the application: keeping your choice to turn effects on or off, the admin key, if you are an authenticated
          administrator, and an anonymous identifier, generated at random in your browser. This identifier is sent to our server along with
          your Manager mode matches, so that only you can see and continue them. It contains no name, email or any
          other data of yours. If you clear your browser data, you lose access to your previous matches.
        </p>
      </section>
      <section>
        <h2>4. Open and auditable code</h2>
        <p>
          All of FF15&apos;s source code is auditable and transparent, allowing any member of the community to inspect
          exactly how data is handled, from the frontend to the database.
        </p>
      </section>
      <section>
        <h2>5. Language cookie</h2>
        <p>
          FF15 uses one cookie of its own, <em>ff15_lang</em>. It is only created when you switch language in the
          footer, holds &ldquo;pt&rdquo; or &ldquo;en&rdquo; and lasts one year.
        </p>
      </section>
      <p className="!mt-9">
        This page exists in Portuguese and in English: if the versions differ, the Portuguese one prevails.
      </p>
    </>
  );
}
