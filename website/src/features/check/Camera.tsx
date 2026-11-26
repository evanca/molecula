import { useEffect, useRef, useState } from 'react';
import { Alert, Button, CameraIcon, IconCircle } from '../../ui';

export function Camera({ onPhoto, onClose }: { onPhoto: (file: File) => void; onClose: () => void }) {
  const video = useRef<HTMLVideoElement>(null);
  const [ready, setReady] = useState(false);
  const [error, setError] = useState('');
  useEffect(() => {
    let closed = false;
    let stream: MediaStream | undefined;
    async function open() {
      try {
        stream = await navigator.mediaDevices.getUserMedia({ video: { facingMode: { ideal: 'environment' } }, audio: false });
        if (closed) { stream.getTracks().forEach(track => track.stop()); return; }
        if (video.current) video.current.srcObject = stream;
      } catch { if (!closed) setError('Camera unavailable. Allow camera access in Chrome, or close the camera and choose a photo.'); }
    }
    void open();
    return () => { closed = true; stream?.getTracks().forEach(track => track.stop()); };
  }, []);
  async function capture() {
    const el = video.current;
    if (!el?.videoWidth) return;
    const canvas = document.createElement('canvas');
    canvas.width = el.videoWidth; canvas.height = el.videoHeight;
    canvas.getContext('2d')?.drawImage(el, 0, 0);
    const blob = await new Promise<Blob | null>(resolve => canvas.toBlob(resolve, 'image/jpeg', 0.92));
    if (blob && video.current) onPhoto(new File([blob], 'camera.jpg', { type: 'image/jpeg' }));
  }
  return <div className="camera">
    {error ? <div className="media-frame camera-blocked"><IconCircle onCard><CameraIcon /></IconCircle></div>
      : <div className="media-frame"><video autoPlay muted playsInline ref={video} aria-label="Camera preview" onLoadedData={() => setReady(true)} /></div>}
    {error && <Alert>{error}</Alert>}
    <div className="actions"><Button disabled={!ready} onClick={capture}>Take photo</Button><Button variant="secondary" onClick={onClose}>Close camera</Button></div>
  </div>;
}
