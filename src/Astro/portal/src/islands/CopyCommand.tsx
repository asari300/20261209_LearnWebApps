// 起動のコマンドの複写。コマンドの文字はカードの静的な HTML にあり、この島はボタンと結果の表示だけを足す。
import { useEffect, useState } from 'react';
import { COPIED } from './events.ts';

export default function CopyCommand({ command, name }: { command: string; name: string }) {
  const [ready, setReady] = useState(false); // JS が動くまでボタンを出さない
  const [message, setMessage] = useState('');

  useEffect(() => {
    setReady(true);
    // クリップボードの中身は 1 つなので、どれかが複写したら、ほかの島の「複写した」は消す
    const clear = () => setMessage('');
    document.addEventListener(COPIED, clear);
    return () => document.removeEventListener(COPIED, clear);
  }, []);

  async function copy() {
    try {
      await navigator.clipboard.writeText(command);
      document.dispatchEvent(new CustomEvent(COPIED, { detail: name }));
      setMessage('複写した');
    } catch {
      setMessage('複写できない。コマンドを選んで複写する');
    }
  }

  // 外側の span は隠さない。client:visible は島の子要素が画面に入るのを待つので、全部を hidden にすると始まらない
  return (
    <span className="copy">
      <button type="button" hidden={!ready} onClick={copy} aria-label={`${name} の起動コマンドを複写`}>複写</button>
      <span role="status">{message}</span>
    </span>
  );
}
