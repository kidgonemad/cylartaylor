import "./App.scss";
import Experience from "./Experience/Experience";
import IntroScreen from "./components/IntroScreen/IntroScreen";
import LinksBar from "./montana/LinksBar";

function App() {
  return (
    <>
      <IntroScreen />
      <Experience />
      <LinksBar />
    </>
  );
}

export default App;
