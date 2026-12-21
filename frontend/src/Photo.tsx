import first from "./media/menu-a.webp";
import second from "./media/menu-b.webp";
import bowl from "./bowl.png";

const dishes = [
  "Masala Dosa",
  "Idli Sambar",
  "Medu Vada",
  "Lemon Rice",
  "Rava Upma",
  "Chettinad Chicken",
  "Veg Dum Biryani",
  "Paneer Biryani",
  "Hyderabadi Chicken Biryani",
  "Mutton Biryani",
  "Egg Biryani",
  "Jeera Rice",
  "Paneer Butter Masala",
  "Kadai Paneer",
  "Butter Chicken",
  "Dal Makhani",
  "Veg Thali",
  "Rogan Josh",
  "Aloo Paratha",
  "Chole Bhature",
  "Pani Puri",
  "Bhel Puri",
  "Vada Pav",
  "Pav Bhaji",
  "Chocolate Brownie",
  "Gulab Jamun",
  "Rasmalai",
  "Fruit Custard",
  "Peanut Chikki",
  "Dabeli",
  "Veg Hakka Noodles",
  "Veg Manchurian",
  "Schezwan Fried Rice",
  "Egg Fried Rice",
  "Chilli Paneer",
  "Kung Pao Chicken",
  "Grilled Chicken Bowl",
  "Quinoa Salad",
  "Paneer Tikka Salad",
  "Millet Khichdi",
  "Sprouts Chaat",
  "Chicken Kathi Roll",
  "Fish Fry",
  "Crab Masala",
  "Prawn Curry",
  "Mysore Masala Dosa",
];

export function Photo({ name }: { name: string }) {
  const id = dishes.indexOf(name.split(" (")[0]);
  if (id < 0) return <img className="photo" src={bowl} alt="Illustration" />;
  const col = id % 6,
    row = Math.floor((id % 24) / 6);
  return (
    <span
      role="img"
      aria-label={"Representative image of " + name}
      className="photo"
    >
      <span
        style={{
          backgroundImage: "url(" + (id < 24 ? first : second) + ")",
          backgroundPosition: col * 20 + "% " + (row * 100) / 3 + "%",
        }}
      />
    </span>
  );
}
