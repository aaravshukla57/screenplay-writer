import React, { useState } from 'react';

const API_URL = process.env.REACT_APP_ORCHESTRATOR_AGENT_URL;

function App() {
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const [score, setScore] = useState(null);
  const [iteration, setIteration] = useState(null);
  const [editorFeedback, setEditorFeedback] = useState(null);

  const sendMessage = async () => {
    setLoading(true);
    setMessages([...messages, { sender: 'user', text: input }]);
    try {
      const res = await fetch(API_URL, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ message: input })
      });
      const data = await res.json();
      setMessages([...messages, { sender: 'user', text: input }, { sender: 'system', text: data.screenplay }]);
      setScore(data.score);
      setIteration(data.iteration);
      setEditorFeedback(data.editor_feedback);
    } catch (e) {
      setMessages([...messages, { sender: 'user', text: input }, { sender: 'system', text: 'Error: Unable to process.' }]);
    }
    setLoading(false);
    setInput('');
  };

  return (
    <div style={{ maxWidth: 600, margin: 'auto', padding: 20 }}>
      <h2>Screenplay Writer Chat</h2>
      <div style={{ minHeight: 300, border: '1px solid #ccc', padding: 10, marginBottom: 10 }}>
        {messages.map((msg, i) => (
          <div key={i} style={{ textAlign: msg.sender === 'user' ? 'right' : 'left' }}>
            <b>{msg.sender === 'user' ? 'You' : 'System'}:</b> {msg.text}
          </div>
        ))}
      </div>
      <input
        value={input}
        onChange={e => setInput(e.target.value)}
        disabled={loading}
        style={{ width: '80%', marginRight: 10 }}
      />
      <button onClick={sendMessage} disabled={loading || !input}>Send</button>
      {score !== null && <div>Editor Score: {score}</div>}
      {iteration !== null && <div>Iteration: {iteration}</div>}
      {editorFeedback && (
        <div style={{ marginTop: 10 }}>
          <b>Editor Feedback:</b>
          <pre style={{ background: '#f8f8f8', padding: 10 }}>{JSON.stringify(editorFeedback, null, 2)}</pre>
        </div>
      )}
    </div>
  );
}

export default App;
