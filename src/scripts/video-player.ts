// Each video starts as a link to YouTube. Tapping one swaps in the privacy-enhanced player,
// so no YouTube code loads until someone actually wants to watch. Without JavaScript, the link still works.
document.addEventListener('click', event => {
  if (event.defaultPrevented || event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
  const link = (event.target as Element | null)?.closest<HTMLAnchorElement>('a.video[data-video-id]');
  if (!link) return;
  event.preventDefault();

  const id = link.dataset.videoId as string;
  const title = link.dataset.title ?? 'YouTube video';
  const iframe = document.createElement('iframe');
  iframe.src = `https://www.youtube-nocookie.com/embed/${encodeURIComponent(id)}?autoplay=1&rel=0`;
  iframe.title = title;
  iframe.allow = 'autoplay; encrypted-media; picture-in-picture; fullscreen';
  iframe.allowFullscreen = true;

  // A player can't sit inside a link, so the link becomes a plain block holding it
  const player = document.createElement('div');
  player.className = 'video playing';
  const frame = document.createElement('span');
  frame.className = 'frame';
  frame.append(iframe);
  const caption = document.createElement('span');
  caption.className = 'caption';
  caption.textContent = title;
  player.append(frame, caption);
  link.replaceWith(player);
  iframe.focus();
});
