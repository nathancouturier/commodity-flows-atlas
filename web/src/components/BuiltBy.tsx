/** The line that names the author, with the two addresses: the same one at the foot of the About window and of the Controls panel. */
import { AUTHOR } from '../lib/links';

export function BuiltBy(props: { class: string }) {
  return (
    <p class={props.class}>
      <span>
        Built by <b>{AUTHOR.name}</b>
      </span>
      {AUTHOR.links.map((l) => (
        <a key={l.href} href={l.href} target="_blank" rel="noopener" aria-label={`${AUTHOR.name} on ${l.name}`}>
          {l.name}
          <span aria-hidden="true"> ↗</span>
        </a>
      ))}
    </p>
  );
}
