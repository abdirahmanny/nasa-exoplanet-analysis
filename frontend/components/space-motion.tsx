const stars = [
  [4,12,-1], [13,37,-3], [19,8,-4], [27,73,-2], [32,23,-5],
  [45,5,-2], [53,89,-4], [68,14,-1], [76,38,-3], [81,8,-5],
  [92,24,-2], [96,71,-4], [9,93,-3], [39,95,-1], [88,91,-2],
];

export function SpaceMotion() {
  return <div className="space-motion" aria-hidden="true">
    {stars.map(([x,y,delay])=><i key={x} className="twinkle-star"
      style={{left:x+"%",top:y+"%",animationDelay:delay+"s"}}/>)}
    <b className="meteor"/><b className="meteor"/>
  </div>;
}
