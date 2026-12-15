import asyncio,logging,sys,json,itertools
from os import getenv
from dotenv import load_dotenv

from aiogram import Bot, Dispatcher, html, F
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.filters import CommandStart, StateFilter
from aiogram.types import CallbackQuery, Message, ReplyKeyboardRemove, user
from aiogram.fsm.state import State,StatesGroup
from aiogram.fsm.context import FSMContext
from aiogram.utils.keyboard import InlineKeyboardBuilder,ReplyKeyboardBuilder

from groq import Groq

from keyboards import *
from chef_database import *
from locales import TRANSLATIONS

test_dict = {
    "recipe1":"""Ingredients:
- 1 tablespoon vegetable oil
- 1 teaspoon ground cumin
- 1 teaspoon ground coriander
- 1 teaspoon garam masala
- 1 teaspoon smoked paprika
- 1/2 teaspoon cayenne pepper (adjust to taste)
- 1 medium onion, finely diced
- 3 cloves garlic, minced
- 1 tablespoon fresh ginger, grated
- 1 green chili, seeded and finely chopped (optional)
- 1 can (400g) chickpeas, drained and rinsed
- 1 can (400g) diced tomatoes
- 1 cup vegetable broth
- 1 teaspoon turmeric
- Salt to taste
- 1 tablespoon lemon juice
- 2 tablespoons fresh cilantro, chopped
- 1/2 cup coconut milk (optional for creaminess)

Instructions:
1. Heat the oil in a large skillet or pot over medium heat.
2. Add cumin, coriander, garam masala, smoked paprika, and cayenne pepper. Stir for 30 seconds until fragrant.
3. Add onion, garlic, ginger, and green chili if using. Cook until the onion becomes translucent, about 5 minutes.
4. Stir in the chickpeas, diced tomatoes, vegetable broth, and turmeric. Bring the mixture to a simmer.
5. Reduce heat to low, cover, and let it simmer for 15–20 minutes, or until the sauce thickens slightly.
6. Season with salt, then stir in lemon juice and coconut milk if desired. Simmer for another 5 minutes.
7. Remove from heat, stir in chopped cilantro, and adjust seasoning if needed.
8. Serve hot over steamed rice or with warm naan bread. Enjoy!""",
    "recipe2":"recipe_content",
    "recipe3":"recipe_content",
    "recipe4":"recipe_content",
    "recipe5":"recipe_content",
    "recipe6":"recipe_content",
    "recipe7":"recipe_content",
    "recipe8":"recipe_content",
    "recipe9":"recipe_content",
    "recipe10":"recipe_content",
    "recipe11":"recipe_content",
    "recipe12":"recipe_content",
    "recipe13":"recipe_content",
    "recipe14":"recipe_content",
    "recipe15":"recipe_content",
    "recipe16":"recipe_content",
    "recipe17":"recipe_content",
    "recipe18":"recipe_content",
    "recipe19":"recipe_content",
    "recipe20":"recipe_content",
    "recipe21":"recipe_content",
    }

load_dotenv()
TOKEN = getenv("BOT_TOKEN")
LLM = Groq(
    api_key= getenv("GROQ_API_KEY")
)


#NOTE: response text formatting


def t(key: str, language: str = "en", **kwargs) -> str:
    translations = TRANSLATIONS.get(language,TRANSLATIONS["en"])

    text = translations.get(key,TRANSLATIONS["en"].get(key,key))

    return text.format(**kwargs)



dp = Dispatcher()

#defining state group
class RecipeFlow(StatesGroup):
    waiting_for_dish_idea = State()
    reading_faq = State()
    watching_recipe = State()
    writing_custom_recipe = State()
    waiting_for_custom_dish_idea = State()
    waiting_for_fav_dish_idea = State()
    selecting_language = State()
    settings = State()
    changing_language = State()
    selecting_allergy = State()





#NOTE: api calls, main logic

def completion(prompt,model):
    comp = LLM.chat.completions.create(model=model,
                                       messages=[
                                       {"role":"user","content":prompt}
                                       ],
                                       response_format={"type":"json_object"})
    return comp.choices[0].message.content

def text_prompt(prompt,model):
    comp = LLM.chat.completions.create(model=model,
                                       messages=[
                                       {"role":"user","content":prompt}
                                       ],)
    return comp.choices[0].message.content


def text_prompt_completion(prompt:str,model:str = "openai/gpt-oss-20b") -> str:
    return str(text_prompt(prompt,model))

def json_completion(prompt:str, model:str = "openai/gpt-oss-20b") -> dict:
    content = completion(prompt,model)
    print(repr(prompt))
    return json.loads(content)

async def get_dish_ideas(prev:list, state: FSMContext,callback):

    dairy = {await input_allergy_check(callback,"dairy")}
    eggs = {await input_allergy_check(callback,"eggs")}
    peanuts = {await input_allergy_check(callback,"peanuts")}
    treenuts = {await input_allergy_check(callback,"treenuts")}
    wheat = {await input_allergy_check(callback,"wheat")}
    soy = {await input_allergy_check(callback,"soy")}
    fish = {await input_allergy_check(callback,"fish")}
    shellfish = {await input_allergy_check(callback,"shellfish")}
    sesame = {await input_allergy_check(callback,"sesame")}


    dish_dict = json_completion(f"""
    Generate exactly 10 distinct, real dish ideas.

    Output language: {(await state.get_data()).get("lang","en")}

    Cuisine and cultural diversity:
    - Generate dishes from a broad range of international cuisines.
    - Do not associate the requested output language with a particular country, region, or cuisine.
    - Treat language purely as a translation requirement.
    - Include a balanced mix of dishes from different culinary traditions, such as Mediterranean, East Asian, South Asian, Middle Eastern, Latin American, European, and other cuisines.
    - Do not disproportionately favor any single cuisine or region.
    - Avoid generating mostly dishes from one country.

    Culinary quality:
    - Every suggestion must be a recognizable, real dish with an established recipe or a well-known culinary preparation.
    - Use ingredients and combinations that make culinary sense.
    - Avoid random ingredient combinations, unusual substitutions, and gimmicky fusion dishes.
    - Do not combine ingredients simply to make a dish sound creative.
    - Prefer dishes that people could realistically prepare at home.

    Variety:
    - Include a mixture of meat, fish, vegetarian, and other appropriate dishes.
    - Vary cooking methods, main ingredients, textures, and types of dishes.
    - Avoid generating multiple variations of essentially the same dish.

    Exclusions:
    - Do not include these previously suggested dishes: {prev}
    - Do not include duplicates.

    Allergy restrictions:
    - The following values represent the user's food allergies.
    - 1 means the user is allergic to that ingredient.
    - 0 means the user is NOT allergic to that ingredient.
    - Never suggest dishes containing ingredients marked with 1.
    - Ingredients marked with 0 are allowed.
    - If all values are 0, there are no allergy restrictions.
    ALLERGY VALUES: dairy = {dairy}, eggs = {eggs}, peanuts = {peanuts}, treenuts = {treenuts}, shellfish = {shellfish}, soy = {soy}, dairy = {dairy}, wheat = {wheat}, fish = {fish}, sesame = {sesame}

    Output requirements:
    - Return valid JSON only.
    - Use exactly this structure: {{"dish_ideas": ["dish 1", "dish 2"]}}.
    - The array must contain exactly 10 strings.
    - Do not include explanations, markdown, or additional properties.
    """)
    # print(dish_dict)
    dishes = dish_dict.get("dish_ideas",[])
    return dishes


async def format_dish_ideas(dishes:list, state: FSMContext):
    text = f"{html.bold(t("suggested_recipes",(await state.get_data()).get("lang", "en")))}\n"
    for index,dish in enumerate(dishes,start=1):
        text += f"{html.bold(str(index))}. {dish}\n"

    text += f"""
    {html.bold(t("refresh_recipe",(await state.get_data()).get("lang", "en")))}
    {html.bold(t("go_back_main_menu",(await state.get_data()).get("lang", "en")))}
        """
    return text

async def format_fav_dishes(message, state: FSMContext, page=1):
    fav = await dbget_user_fav(user_id=message.from_user.id)
    fav_dishes = fav["fav_dishes"]
    high = 10*page
    low = high-10
    dishes = list(itertools.islice(fav_dishes.keys(),low,high))
    print(dishes)
    await state.update_data(fav_dishes_page_content = dishes)
    # data = await state.get_data()
    # print(data.get("fav_dishes_page_content"))


    text = f"{html.bold(t("fav_recipes_text",(await state.get_data()).get("lang", "en")))}\n"
    for index,dish in enumerate(dishes,start=1):
        text += f"{html.bold(str(index))}. {dish}\n"

    if len(fav_dishes) < 10:
        text += f"""
        {html.bold(t("go_back_main_menu",(await state.get_data()).get("lang", "en")))}
        """

    elif len(fav_dishes) > 10 and page == 1:
        text += f"""
        {html.bold(t("fav_recipes_next_page",(await state.get_data()).get("lang", "en")))}
        {html.bold(t("go_back_main_menu",(await state.get_data()).get("lang", "en")))}
        """
    elif len(fav_dishes) < 10*page:
        text += f"""
        {html.bold(t("fav_recipes_prev_page",(await state.get_data()).get("lang", "en")))}
        {html.bold(t("go_back_main_menu",(await state.get_data()).get("lang", "en")))}
        """
    else:
        text += f"""
        {html.bold(t("fav_recipes_prev_page",(await state.get_data()).get("lang", "en")))}
        {html.bold(t("fav_recipes_next_page",(await state.get_data()).get("lang", "en")))}
        {html.bold(t("go_back_main_menu",(await state.get_data()).get("lang", "en")))}
        """

    return text



async def format_custom_dish_ideas(dishes:list, state: FSMContext):
    text = f"{html.bold(t("suggested_recipes",(await state.get_data()).get("lang", "en")))}\n"
    for index,dish in enumerate(dishes,start=1):
        text += f"{html.bold(str(index))}. {dish}\n"

    text += f"""
    {html.bold(t("go_back_craft",(await state.get_data()).get("lang", "en")))}
    {html.bold(t("go_back_main_menu",(await state.get_data()).get("lang", "en")))}
        """
    return text


async def generate_recipe(recipe_name:str, state: FSMContext):
    unformatted_recipe = text_prompt_completion(f"""
    Generate the recipe for {recipe_name} in this language: {(await state.get_data()).get("lang", "en")},
    Do not include the name of the recipe at the top of the response.
    Do not use Markdown (like # or **), and do not use unsupported HTML tags (like <h2>, <ul>, <li>). 
    To make text bold, use ONLY the <b>text</b> tag. For new lines, use standard \\n characters.
    """)
    return unformatted_recipe


async def custom_recipe_valid_check(user_input:str,callback):

    dairy = {await input_allergy_check(callback,"dairy")}
    eggs = {await input_allergy_check(callback,"eggs")}
    peanuts = {await input_allergy_check(callback,"peanuts")}
    treenuts = {await input_allergy_check(callback,"treenuts")}
    wheat = {await input_allergy_check(callback,"wheat")}
    soy = {await input_allergy_check(callback,"soy")}
    fish = {await input_allergy_check(callback,"fish")}
    shellfish = {await input_allergy_check(callback,"shellfish")}
    sesame = {await input_allergy_check(callback,"sesame")}

    answer_dict = json_completion(f"""
    Determine whether the user's input is related to cooking or food preparation.

    Input: "{user_input}"

    The input can be written in English, Russian, or Polish.

    A valid input includes ANY of the following:
    - A list of food ingredients.
    - A description of a dish the user wants to prepare.
    - A food preference, such as spicy, sweet, vegetarian, creamy, healthy, or low-calorie food.
    - A cuisine preference, such as Italian, Japanese, Mexican, or Indian food.
    - A cooking method, such as grilling, baking, frying, or boiling.
    - A combination of ingredients and food preferences.
    - A natural-language sentence expressing an intention to cook or prepare a dish.

    Examples of valid inputs:
    - "chicken, rice, tomatoes"
    - "I want to make something spicy"
    - "я хочу приготовить что-то острое"
    - "хочу приготовить пасту с грибами"
    - "chcę zrobić coś wegetariańskiego"
    - "something sweet with apples"
    - "a traditional Japanese dinner"

    Invalid inputs include:
    - Questions or requests unrelated to food preparation.
    - Random words or meaningless text.
    - Requests for programming, mathematics, general knowledge, etc.

    Do not require the user to provide a complete recipe or a list of ingredients. General food preferences are sufficient.

    If the user input contains the allergies with value of 1 from this list:dairy = {dairy}, eggs = {eggs}, peanuts = {peanuts}, treenuts = {treenuts}, shellfish = {shellfish}, soy = {soy}, dairy = {dairy}, wheat = {wheat}, fish = {fish}, sesame = {sesame}
    Return False

    Return JSON only in this format:
    {{"answer": true}}
    or
    {{"answer": false}}
    """)
    answer = answer_dict.get("answer",False)
    return answer

async def get_custom_dish_ideas(description:str, state: FSMContext):
    dish_dict = json_completion(f"""
    Generate exactly 5 distinct, real dish ideas based on the user's input.

    Output language: {(await state.get_data()).get("lang", "en")}

    User input: "{description}"

    Understanding user input:
    - Treat the user's input as the primary requirement for generating suggestions.
    - If the input contains ingredients, every suggested dish must use all explicitly mentioned ingredients as meaningful components of the dish.
    - If the input describes a type of food, cuisine, cooking method, or particular dish, all suggestions must match that description.
    - If the input contains both ingredients and a dish description, satisfy both requirements.
    - Do not ignore, replace, or arbitrarily add alternatives to the user's requested ingredients.
    - You may add common complementary ingredients that make culinary sense.

    Culinary quality:
    - Suggest only real dishes with established recipes or recognizable culinary preparations.
    - Use ingredients that complement each other.
    - Avoid random, unusual, or implausible ingredient combinations.
    - Prefer practical dishes that can realistically be prepared at home.
    - Do not invent dishes just to satisfy the requested variety.

    Variety:
    - Generate 5 meaningfully different dishes.
    - Vary preparation methods and combinations of ingredients where possible.
    - Do not generate multiple variations of essentially the same dish.

    Language and cuisine:
    - Write all dish names in the requested language.
    - Do not associate the output language with a particular country's cuisine.
    - Choose cuisines based on the user's input, not the language.

    Output requirements:
    - Return valid JSON only.
    - Use exactly this structure: {{"dish_ideas": ["dish 1", "dish 2"]}}.
    - The array must contain exactly 5 strings.
    - Do not include explanations, markdown, or additional properties.

    """)
    dishes = dish_dict.get("dish_ideas",[])
    return dishes


@dp.message(RecipeFlow.writing_custom_recipe)
async def take_custom_recipe_input(message: Message, state: FSMContext, bot: Bot):
    user_data = await state.get_data()

    first_message = user_data.get("custom_recipe_first_message")

    user_input = str(message.text)

    if await custom_recipe_valid_check(user_input,message):

        dishes = await get_custom_dish_ideas(user_input,state)
        text = await format_custom_dish_ideas(dishes,state)
        inline_message = await message.answer(text=text,
                             reply_markup=INLINE_CUSTOM_DISH_IDEAS_KEYBOARD)
        reply_message = await message.answer(text=f"{html.bold(t("custom_recipe_numbers",(await state.get_data()).get("lang", "en")))}",
                             reply_markup=REPLY_CUSTOM_DISH_IDEAS_KEYBOARD)
        await state.set_state(RecipeFlow.waiting_for_custom_dish_idea)

        await bot.delete_message(chat_id=message.chat.id,
                                 message_id=first_message.message_id)
        await state.update_data(custom_recipe_reply_message = reply_message)
        await state.update_data(custom_recipe_inline_message = inline_message)
        await state.update_data(custom_dish_ideas = dishes)

    else:

        custom_recipe_wrong_description = await message.answer(text=t("bad_input_text",(await state.get_data()).get("lang", "en"),user_input = user_input))
        await state.update_data(custom_recipe_wrong_description = custom_recipe_wrong_description)


async def fav_dish_inline_keyboard(message, state: FSMContext):
    user_data = await state.get_data()
    page = user_data.get("fav_dish_page",int)

    fav = await dbget_user_fav(user_id=message.from_user.id)
    fav_dishes = fav["fav_dishes"]

    if page == 1 and len(fav_dishes) > 10*page:
        buttons = {
            '➡': "fav_dish_next_page",
            '❌': "fav_dish_main_menu"
        }
    elif page == 1 and len(fav_dishes) < 10*page:
        buttons = {
            '❌': "fav_dish_main_menu"
        }
    elif len(fav_dishes) > 10*page:
        buttons = {
            '⬅': "fav_dish_previous_page",
            '➡': "fav_dish_next_page",
            '❌': "fav_dish_main_menu"
        }
    else:
        buttons = {
            '⬅': "fav_dish_previous_page",
            '❌': "fav_dish_main_menu"
        }


    builder = InlineKeyboardBuilder()

    for key,value in buttons.items():
        builder.button(
            text=key,
            callback_data=value
        )

    return builder.as_markup()

async def fav_dish_reply_keyboard(state: FSMContext):
    user_data = await state.get_data()
    dishes = user_data.get("fav_dishes_page_content",list)
    buttons = list(RANDOM_IDEAS_INDEX.keys())

    builder = ReplyKeyboardBuilder()

    for index in range(len(dishes)):
        # print(index)
        builder.button(
            text= buttons[index]
        )
    builder.adjust(5)
    return builder.as_markup(resize_keyboard = True)

async def fav_dish_reply_message(state: FSMContext):
    user_data = await state.get_data()
    dishes = user_data.get("fav_dishes_page_content",list)

    numbers = list(RANDOM_IDEAS_INDEX.keys())

    if len(dishes) == 0:
        text = t("no_fav",(await state.get_data()).get("lang", "en"))
    elif len(dishes) == 1:
        text = t("one_fav",(await state.get_data()).get("lang", "en"))
    else:
        max_number = numbers[len(dishes)-1]
        text = t("fav_recipes_number_text",(await state.get_data()).get("lang", "en"),max_number=max_number)

    return text


async def allergy_check(message,allergy:str):
    allergy_value = await dbget_user_allergie(message.from_user.id,allergy)
    if allergy_value == 0:
        return "❌"
    else:
        return "✅"

async def input_allergy_check(message,allergy:str):
    # allergy_value = await dbget_user_allergie(message.from_user.id,allergy)
    # if allergy_value == 0:
    #     return False
    # else:
    #     return True
    return await dbget_user_allergie(message.from_user.id, allergy)


async def allergies_text(state,callback):
    return t("allergies_text",
         (await state.get_data()).get("lang", "en"),
         dairy = await allergy_check(callback,"dairy"),
         eggs = await allergy_check(callback,"eggs"),
         peanuts = await allergy_check(callback,"peanuts"),
         treenuts = await allergy_check(callback,"treenuts"),
         wheat = await allergy_check(callback,"wheat"),
         soy = await allergy_check(callback,"soy"),
         fish = await allergy_check(callback,"fish"),
         shellfish = await allergy_check(callback,"shellfish"),
         sesame = await allergy_check(callback,"sesame")
        )


#NOTE: inline keyboard logic

@dp.callback_query(F.data == "pressed reload")
async def handle_dishideas_reload(callback: CallbackQuery, state: FSMContext):
    await callback.answer(t("callback_reloading",(await state.get_data()).get("lang", "en")))

    user_data = await state.get_data()

    dishes = await get_dish_ideas(user_data.get("used_recipes_ideas",[]),state,callback)
    await state.update_data(used_recipes_ideas=dishes)

    text = await format_dish_ideas(dishes,state)

    await callback.message.edit_text(text=text,
                                     reply_markup=INLINE_DISH_IDEAS_KEYBOARD)



@dp.callback_query(F.data == "pressed X")
async def handle_dishideas_close(callback: CallbackQuery, bot: Bot, state: FSMContext):
    await callback.answer(t("callback_returning_to_main_menu",(await state.get_data()).get("lang", "en")))

    user_data = await state.get_data()
    suggest_recipe_reply_message = user_data.get("suggest_recipe_reply_message")

    await bot.delete_message(
        chat_id=callback.message.chat.id,
        message_id=callback.message.message_id
    )

    await bot.delete_message(chat_id=callback.message.chat.id,
                             message_id=suggest_recipe_reply_message)



    await send_to_main_menu(
        chat_id = callback.message.chat.id,
        full_name = callback.from_user.full_name,
        state = state,
        bot = bot,
        message = callback
    )



@dp.callback_query(F.data == "custom_recipe_message_back")
async def handle_custom_recipe_message_back(callback: CallbackQuery, bot: Bot, state: FSMContext):
    await callback.answer(t("callback_returning_to_main_menu",(await state.get_data()).get("lang", "en")))

    await bot.delete_message(
        chat_id=callback.message.chat.id,
        message_id=callback.message.message_id
    )


    await send_to_main_menu(
        chat_id = callback.message.chat.id,
        full_name = callback.from_user.full_name,
        state = state,
        bot = bot,
        message = callback
    )


@dp.callback_query(F.data == "faq_go_back")
async def handle_faq_go_back(callback: CallbackQuery, bot: Bot, state: FSMContext):
    await callback.answer(t("callback_returning_to_main_menu",(await state.get_data()).get("lang", "en")))


    await bot.delete_message(
            chat_id=callback.message.chat.id,
            message_id=callback.message.message_id
        )

    await send_to_main_menu(
        chat_id = callback.message.chat.id,
        full_name = callback.from_user.full_name,
        state = state,
        bot = bot,
        message = callback

    )

@dp.callback_query(F.data == "settings_go_back")
async def handle_faq_go_back(callback: CallbackQuery, bot: Bot, state: FSMContext):
    await callback.answer(t("callback_returning_to_main_menu",(await state.get_data()).get("lang", "en")))


    await bot.delete_message(
            chat_id=callback.message.chat.id,
            message_id=callback.message.message_id
        )

    await send_to_main_menu(
        chat_id = callback.message.chat.id,
        full_name = callback.from_user.full_name,
        state = state,
        bot = bot,
        message = callback

    )


@dp.callback_query(F.data == "recipe_go_back")
async def handle_recipe_go_back(callback: CallbackQuery, state: FSMContext):
    await callback.answer(t("callback_returning_to_sugg_recipes",(await state.get_data()).get("lang", "en")))

    user_data = await state.get_data()
    await state.set_state(RecipeFlow.waiting_for_dish_idea)
    dishes = user_data.get("used_recipes_ideas",[])
    text = await format_dish_ideas(dishes,state)
    # print(await state.get_state())

    reply_message = await callback.message.answer(text=f"{html.bold(t("random_recipe_numbers",(await state.get_data()).get("lang", "en")))}", reply_markup=REPLY_DISH_IDEAS_KEYBOARD)
    await state.update_data(suggest_recipe_reply_message = reply_message.message_id)


    await callback.message.edit_text(text=text,
                                     reply_markup=INLINE_DISH_IDEAS_KEYBOARD)


@dp.callback_query(F.data == "custom_recipe_go_back")
async def handle_custom_recipe_go_back(callback: CallbackQuery, state: FSMContext):
    await callback.answer(t("callback_returning_to_sugg_recipes",(await state.get_data()).get("lang", "en")))

    user_data = await state.get_data()
    await state.set_state(RecipeFlow.waiting_for_custom_dish_idea)
    dishes = user_data.get("custom_dish_ideas",[])
    print(dishes)
    text = await format_custom_dish_ideas(dishes,state)

    reply_message = await callback.message.answer(text=f"{html.bold(t("custom_recipe_numbers",(await state.get_data()).get("lang", "en")))}",
                             reply_markup=REPLY_CUSTOM_DISH_IDEAS_KEYBOARD)
    await state.update_data(custom_recipe_reply_message = reply_message)


    await callback.message.edit_text(text=text,
                                     reply_markup=INLINE_CUSTOM_DISH_IDEAS_KEYBOARD)

@dp.callback_query(F.data == "fav_recipe_go_back")
async def handle_fav_recipe_go_back(callback: CallbackQuery, state: FSMContext):
    await callback.answer(t("callback_returning_to_fav_recipes",(await state.get_data()).get("lang", "en")))

    user_data = await state.get_data()
    await state.set_state(RecipeFlow.waiting_for_fav_dish_idea)
    page = user_data.get("fav_dish_page",int)

    text = await format_fav_dishes(callback,state,page=page)

    reply_message = await callback.message.answer(text=f"{html.bold(await fav_dish_reply_message(state))}",
                         reply_markup=await fav_dish_reply_keyboard(state))

    await state.update_data(fav_recipe_reply_message = reply_message.message_id)


    await callback.message.edit_text(text=text,
                                     reply_markup=await fav_dish_inline_keyboard(callback,state))


@dp.callback_query(F.data == "custom_recipes_back_to_first")
async def handle_custom_recipes_go_back(callback: CallbackQuery, state: FSMContext, bot: Bot):
    await callback.answer(t("callback_returning_to_crafting_recipes",(await state.get_data()).get("lang", "en")))

    user_data = await state.get_data()
    number_message = user_data.get("custom_recipe_reply_message")
    await state.set_state(RecipeFlow.writing_custom_recipe)

    text = t("custom_recipe_text",(await state.get_data()).get("lang", "en"))

    first_message = await callback.message.edit_text(text=text,
                                                     reply_markup=INLINE_KEYBOARD_CUSTOM_RECIPE_MESSAGE)

    await state.update_data(custom_recipe_first_message = first_message)
    await bot.delete_message(chat_id=number_message.chat.id,
                             message_id=number_message.message_id)

@dp.callback_query(F.data == "custom_recipes_main_menu")
async def handle_custom_recipes_main_menu(callback: CallbackQuery, state: FSMContext, bot: Bot):
    await callback.answer(t("callback_returning_to_main_menu",(await state.get_data()).get("lang", "en")))
    user_data = await state.get_data()

    number_message = user_data.get("custom_recipe_reply_message")


    await bot.delete_message(chat_id=callback.message.chat.id,
                             message_id=callback.message.message_id)
    await bot.delete_message(chat_id=number_message.chat.id,
                             message_id=number_message.message_id)

    await send_to_main_menu(
        chat_id = callback.message.chat.id,
        full_name = callback.from_user.full_name,
        state = state,
        bot = bot,
        message = callback
    )


@dp.callback_query(F.data == "recipe_add_fav")
async def handle_add_fav_recipe(callback: CallbackQuery, state: FSMContext):
    await callback.answer(t("callback_recipe_was_added_to_fav",(await state.get_data()).get("lang", "en")))
    user_data = await state.get_data()

    await state.update_data(fav_recipe_dict = {user_data.get("current_recipe_name"):user_data.get("current_recipe")})
    # global test_dict2
    # test_dict2 = {user_data.get("current_recipe_name"):user_data.get("current_recipe")}
    # print(test_dict2)
    fav = await dbget_user_fav(user_id=callback.from_user.id)
    print(fav)
    fav["fav_dishes"][user_data.get("current_recipe_name")] = user_data.get("current_recipe")
    print(fav)
    json_data = json.dumps(fav)
    await db_update_user_fav(json_data = json_data, user_id = callback.from_user.id)


@dp.callback_query(F.data == "recipe_remove_fav")
async def handle_remove_fav_recipe(callback: CallbackQuery, state: FSMContext):
    await callback.answer(t("callback_recipe_was_removed_from_fav",(await state.get_data()).get("lang", "en")))
    user_data = await state.get_data()
    current_recipe = user_data.get("current_recipe_name")

    # test_dict2.pop(current_recipe)
    fav = await dbget_user_fav(user_id=callback.from_user.id)
    fav_dishes = fav["fav_dishes"]
    fav_dishes.pop(current_recipe,None)
    json_data = json.dumps(fav)
    await db_update_user_fav(json_data=json_data,user_id=callback.from_user.id)





@dp.callback_query(F.data == "fav_dish_next_page")
async def handle_fav_dish_next_page(callback: CallbackQuery, state: FSMContext, bot: Bot):
    user_data = await state.get_data()
    page = user_data.get("fav_dish_page",int)

    callback.answer()
    await state.update_data(fav_dish_page = page+1)
    text = await format_fav_dishes(callback,state,page=page+1)
    inline_message = await callback.message.edit_text(text=text,
                                     reply_markup=await fav_dish_inline_keyboard(callback,state))

    await bot.delete_message(message_id=user_data.get("fav_recipe_reply_message"),
                             chat_id=callback.message.chat.id)

    reply_message = await callback.message.answer(text=f"{html.bold(await fav_dish_reply_message(state))}",
                         reply_markup=await fav_dish_reply_keyboard(state))

    await state.update_data(fav_recipe_reply_message = reply_message.message_id)
    await state.update_data(fav_recipe_inline_message = inline_message)



@dp.callback_query(F.data == "fav_dish_previous_page")
async def handle_fav_dish_previous_page(callback: CallbackQuery, state: FSMContext, bot: Bot):
    user_data = await state.get_data()
    page = user_data.get("fav_dish_page",int)

    callback.answer()
    await state.update_data(fav_dish_page = page-1)
    text = await format_fav_dishes(callback,state,page=page-1)

    inline_message = await callback.message.edit_text(text=text,
                                     reply_markup=await fav_dish_inline_keyboard(callback,state))

    await bot.delete_message(message_id=user_data.get("fav_recipe_reply_message"),
                             chat_id=callback.message.chat.id)

    reply_message = await callback.message.answer(text=f"{html.bold(await fav_dish_reply_message(state))}",
                         reply_markup=await fav_dish_reply_keyboard(state))

    await state.update_data(fav_recipe_reply_message = reply_message.message_id)
    await state.update_data(fav_recipe_inline_message = inline_message)


@dp.callback_query(F.data == "fav_dish_main_menu")
async def handle_fav_dish_main_menu(callback: CallbackQuery, bot: Bot, state: FSMContext):
    await callback.answer(t("callback_returning_to_main_menu",(await state.get_data()).get("lang", "en")))

    user_data = await state.get_data()
    reply_message = user_data.get("fav_recipe_reply_message")

    await bot.delete_message(
        chat_id=callback.message.chat.id,
        message_id=callback.message.message_id
    )

    await bot.delete_message(chat_id=callback.message.chat.id,
                             message_id=reply_message)



    await send_to_main_menu(
        chat_id = callback.message.chat.id,
        full_name = callback.from_user.full_name,
        state = state,
        bot = bot,
        message = callback
    )


@dp.callback_query(F.data == "settings_language")
async def handle_settings_language(callback: CallbackQuery, state: FSMContext, bot: Bot):
    await state.set_state(RecipeFlow.changing_language)

    await callback.answer()

    await bot.delete_message(chat_id=callback.message.chat.id,
                             message_id=callback.message.message_id)

    await callback.message.answer(text=t("change_language_text",(await state.get_data()).get("lang", "en")),reply_markup=LANGUAGE_INLINE_KEYBOARD)



@dp.callback_query(F.data.in_(LANGUAGE_INLINE_KEYS))
async def handle_settings_language_change(callback: CallbackQuery, state: FSMContext, bot: Bot):

    if callback.data == "en":
        await callback.answer(t("callback_language_change",language = "en"))
        await dbupdate_user_language(language="en",user_id=callback.from_user.id)
        await state.update_data(lang = "en")

    elif callback.data == "pl":
        await callback.answer(t("callback_language_change",language = "pl"))
        await dbupdate_user_language(language="pl",user_id=callback.from_user.id)
        await state.update_data(lang = "pl")

    elif callback.data == "ru":
        await callback.answer(t("callback_language_change",language = "ru"))
        await dbupdate_user_language(language="ru",user_id=callback.from_user.id)
        await state.update_data(lang = "ru")

    else:
        await callback.answer()
        await bot.delete_message(chat_id=callback.message.chat.id,
                             message_id=callback.message.message_id)
        await callback.message.answer(text=t("settings_text",(await state.get_data()).get("lang", "en")),
                         reply_markup=SETTINGS_INLINE_KEYBOARD)


@dp.callback_query(F.data == "settings_allergies")
async def handle_settings_allergies(callback: CallbackQuery, state: FSMContext, bot: Bot):
    await state.set_state(RecipeFlow.selecting_allergy)

    await callback.answer()

    await bot.delete_message(chat_id=callback.message.chat.id,
                             message_id=callback.message.message_id)


    await callback.message.answer(text=await allergies_text(state,callback),
                                  reply_markup=ALLERGIES_INLINE_KEYBOARD)


@dp.callback_query(F.data.in_(ALLERGIES_CALLBACK_INDEX))
async def handle_settings_allergies_change(callback: CallbackQuery, state: FSMContext, bot: Bot):

    allergy = ALLERGIES_CALLBACK_INDEX.get(str(callback.data))

    await callback.answer()
    await db_toggle_allergy(callback.from_user.id,str(allergy))
    await callback.message.edit_text(text= await allergies_text(state,callback),
                                     reply_markup=ALLERGIES_INLINE_KEYBOARD)


@dp.callback_query(F.data == "allergies_go_back")
async def handle_settings_allergies_go_back(callback: CallbackQuery, state: FSMContext, bot: Bot):

    await callback.answer()
    await bot.delete_message(chat_id=callback.message.chat.id,
                         message_id=callback.message.message_id)
    await callback.message.answer(text=t("settings_text",(await state.get_data()).get("lang", "en")),
                     reply_markup=SETTINGS_INLINE_KEYBOARD)



#NOTE: bot commands


@dp.message(CommandStart())
async def command_start_handler(message: Message, state: FSMContext, bot: Bot) -> None:

    await dbcreate_tables()

    print(await dbget_user_allergie(user_id=614763170,allergy="dairy"))

    await ask_for_language(
        full_name = message.from_user.full_name,
        state = state,
        bot = bot,
        user_id = message.from_user.id,
        chat_id = message.chat.id
    )

    # await send_to_main_menu(
    #     chat_id = message.chat.id,
    #     full_name = message.from_user.full_name,
    #     state = state,
    #     bot = bot
    # )
    #



#NOTE: reply keyboards handlers

@dp.message(F.text.in_(LANGUAGE_INDEX.keys()), RecipeFlow.selecting_language)
async def handle_selecting_language(message: Message, state: FSMContext, bot: Bot):

    selected_language = LANGUAGE_INDEX[str(message.text)]

    await dbupdate_user_language(language=selected_language,user_id=message.from_user.id)
    await state.update_data(lang = selected_language)

    # if selected_language == "en":
    #     text = "Language set to English... Returning to main menu"
    # elif selected_language == "pl":
    #     text = "Język ustawiony na polski... Powrót do menu głównego"
    # elif selected_language == "ru":
    #     text = "Язык установлен на русский... Возврат к главному меню"

    # await message.answer(text=text)

    await send_to_main_menu(
            chat_id = message.chat.id,
            full_name = message.from_user.full_name,
            state = state,
            bot = bot,
            message = message
        )



@dp.message(F.text == "🧠", StateFilter(None))
async def show_suggest_recipe(message: Message, state: FSMContext, bot: Bot):
    user_data = await state.get_data()

    old_menu_id = user_data.get("menu_message_id")

    if old_menu_id:
        try:
            await bot.delete_message(chat_id=message.chat.id,message_id=old_menu_id)
        except Exception:
            pass

    dishes = await get_dish_ideas(user_data.get("used_recipes_ideas",[]),state,message)

    await state.update_data(used_recipes_ideas=dishes)
    await state.set_state(RecipeFlow.waiting_for_dish_idea)

    text = await format_dish_ideas(dishes,state)

    clear_msg = await message.answer(text='thinking...',reply_markup=ReplyKeyboardRemove())

    inline_message = await message.answer(text=text,
                         reply_markup=INLINE_DISH_IDEAS_KEYBOARD)

    reply_message = await message.answer(text=f"{html.bold(t("random_recipe_numbers",(await state.get_data()).get("lang", "en")))}", reply_markup=REPLY_DISH_IDEAS_KEYBOARD)

    await state.update_data(suggest_recipe_reply_message = reply_message.message_id)
    await state.update_data(suggest_recipe_inline_message = inline_message)

    await bot.delete_message(chat_id=message.chat.id,
                             message_id=message.message_id)
    await bot.delete_message(chat_id=message.chat.id,
                             message_id=clear_msg.message_id)



@dp.message(F.text == "📝", StateFilter(None))
async def generate_custom_recipe(message: Message, state: FSMContext, bot: Bot):
    user_data = await state.get_data()

    old_menu_id = user_data.get("menu_message_id")

    if old_menu_id:
        try:
            await bot.delete_message(chat_id=message.chat.id,message_id=old_menu_id)
        except Exception:
            pass

    await state.set_state(RecipeFlow.writing_custom_recipe)

    await bot.delete_message(chat_id=message.chat.id,
                             message_id=message.message_id)


    first_message = await message.answer(text=t("custom_recipe_text",(await state.get_data()).get("lang", "en")),
                         reply_markup=INLINE_KEYBOARD_CUSTOM_RECIPE_MESSAGE)
    await state.update_data(custom_recipe_first_message=first_message)



@dp.message(F.text.in_(RANDOM_IDEAS_INDEX.keys()), RecipeFlow.waiting_for_dish_idea)
async def generate_show_suggest_recipe(message: Message, state: FSMContext, bot: Bot):
    user_data = await state.get_data()
    dishes = user_data.get("used_recipes_ideas",[])
    inline_message = user_data.get("suggest_recipe_inline_message",str)

    await state.set_state(RecipeFlow.watching_recipe)

    index = RANDOM_IDEAS_INDEX[str(message.text)]

    unformatted_recipe = (await generate_recipe(dishes[index],state)).replace("\\n","\n")

    text = f"{html.bold(dishes[index])}👨‍🍳\n"
    text += unformatted_recipe
    text += "\n\n"
    text += t("watching_recipe_buttons_text",(await state.get_data()).get("lang", "en"))
    await state.update_data(current_recipe_name = dishes[index],
                            current_recipe = unformatted_recipe)

    clear_msg = await message.answer(text='thinking...',reply_markup=ReplyKeyboardRemove())


    await inline_message.edit_text(text=text,
                         parse_mode="HTML",
                         reply_markup=DISH_IDEAS_RECIPE_KEYBOARD)


    await bot.delete_message(chat_id=message.chat.id,
                             message_id=message.message_id)
    await bot.delete_message(chat_id=message.chat.id,
                             message_id=clear_msg.message_id)
    await bot.delete_message(chat_id=message.chat.id,
                             message_id=user_data.get("suggest_recipe_reply_message",int)
                             )



@dp.message(F.text.in_(CUSTOM_IDEAS_INDEX.keys()),RecipeFlow.waiting_for_custom_dish_idea)
async def generate_show_custom_recipe(message: Message, state: FSMContext, bot: Bot):
    user_data = await state.get_data()
    dishes = user_data.get("custom_dish_ideas",[])
    inline_message = user_data.get("custom_recipe_inline_message",str)
    reply_message = user_data.get("custom_recipe_reply_message",str)

    await state.set_state(RecipeFlow.watching_recipe)

    index = CUSTOM_IDEAS_INDEX[str(message.text)]

    unformatted_recipe = (await generate_recipe(dishes[index],state)).replace("\\n","\n")
    text = f"{html.bold(dishes[index])}👨‍🍳\n"
    text += unformatted_recipe
    text += "\n\n"
    text += t("watching_recipe_buttons_text",(await state.get_data()).get("lang", "en"))
    await state.update_data(current_recipe_name = dishes[index],
                            current_recipe = unformatted_recipe)

    clear_msg = await message.answer(text='thinking...',reply_markup=ReplyKeyboardRemove())


    await inline_message.edit_text(text=text,
                         parse_mode="HTML",
                         reply_markup=CUSTOM_DISH_IDEAS_RECIPE_KEYBOARD)


    await bot.delete_message(chat_id=message.chat.id,
                             message_id=message.message_id)
    await bot.delete_message(chat_id=message.chat.id,
                             message_id=clear_msg.message_id)
    await bot.delete_message(chat_id=message.chat.id,
                             message_id=reply_message.message_id
                             )


@dp.message(F.text == '❓', StateFilter(None))
async def show_help(message: Message, state: FSMContext, bot: Bot):
    user_data = await state.get_data()

    old_menu_id = user_data.get("menu_message_id")

    if old_menu_id:
        try:
            await bot.delete_message(chat_id=message.chat.id,message_id=old_menu_id)
        except Exception:
            pass

    await state.set_state(RecipeFlow.reading_faq)

    clear_msg = await message.answer(text='thinking...',reply_markup=ReplyKeyboardRemove())

    await message.answer(text=t("faq",(await state.get_data()).get("lang", "en")),
                         reply_markup=FAQ_KEYBOARD)

    await bot.delete_message(chat_id=message.chat.id,
                                 message_id=message.message_id)
    await bot.delete_message(chat_id=message.chat.id,
                                 message_id=clear_msg.message_id)


@dp.message(F.text == '⚙', StateFilter(None))
async def show_help(message: Message, state: FSMContext, bot: Bot):
    user_data = await state.get_data()

    old_menu_id = user_data.get("menu_message_id")

    if old_menu_id:
        try:
            await bot.delete_message(chat_id=message.chat.id,message_id=old_menu_id)
        except Exception:
            pass

    await state.set_state(RecipeFlow.settings)

    clear_msg = await message.answer(text='thinking...',reply_markup=ReplyKeyboardRemove())

    await message.answer(text=t("settings_text",(await state.get_data()).get("lang", "en")),
                         reply_markup=SETTINGS_INLINE_KEYBOARD)

    await bot.delete_message(chat_id=message.chat.id,
                                 message_id=message.message_id)
    await bot.delete_message(chat_id=message.chat.id,
                                 message_id=clear_msg.message_id)


@dp.message(F.text == '⭐', StateFilter(None))
async def show_fav_recipes(message: Message, state: FSMContext, bot: Bot):
    user_data = await state.get_data()

    await state.update_data(fav_dish_page = 1)

    old_menu_id = user_data.get("menu_message_id")

    if old_menu_id:
        try:
            await bot.delete_message(chat_id=message.chat.id,message_id=old_menu_id)
        except Exception:
            pass

    await state.set_state(RecipeFlow.waiting_for_fav_dish_idea)

    text = await format_fav_dishes(message,state,page=1)

    clear_msg = await message.answer(text='thinking...',reply_markup=ReplyKeyboardRemove())

    inline_message = await message.answer(text=text,
                         reply_markup=await fav_dish_inline_keyboard(message,state))

    reply_message = await message.answer(text=f"{html.bold(await fav_dish_reply_message(state))}",
                         reply_markup=await fav_dish_reply_keyboard(state))

    await state.update_data(fav_recipe_reply_message = reply_message.message_id)
    await state.update_data(fav_recipe_inline_message = inline_message)

    await bot.delete_message(chat_id=message.chat.id,
                             message_id=message.message_id)
    await bot.delete_message(chat_id=message.chat.id,
                             message_id=clear_msg.message_id)

@dp.message(F.text.in_(RANDOM_IDEAS_INDEX.keys()), RecipeFlow.waiting_for_fav_dish_idea)
async def generate_show_fav_recipe(message: Message, state: FSMContext, bot: Bot):
    user_data = await state.get_data()
    dishes = user_data.get("fav_dishes_page_content",[])
    inline_message = user_data.get("fav_recipe_inline_message",str)

    fav = await dbget_user_fav(user_id=message.from_user.id)
    fav_dishes = fav["fav_dishes"]

    await state.set_state(RecipeFlow.watching_recipe)

    index = RANDOM_IDEAS_INDEX[str(message.text)]
    # print(test_dict2[dishes[index]])
    recipe = str(fav_dishes[dishes[index]])

    text = f"{html.bold(dishes[index])}👨‍🍳\n"
    text += recipe
    text += "\n\n"
    text += t("watching_fav_recipe_buttons_text",(await state.get_data()).get("lang", "en"))
    await state.update_data(current_recipe_name = dishes[index])

    clear_msg = await message.answer(text='thinking...',reply_markup=ReplyKeyboardRemove())


    await inline_message.edit_text(text=text,
                         parse_mode="HTML",
                         reply_markup=FAV_DISH_RECIPE_KEYBOARD)


    await bot.delete_message(chat_id=message.chat.id,
                             message_id=message.message_id)
    await bot.delete_message(chat_id=message.chat.id,
                             message_id=clear_msg.message_id)
    await bot.delete_message(chat_id=message.chat.id,
                             message_id=user_data.get("fav_recipe_reply_message",int)
                             )


#NOTE: cornercases

@dp.message(F.text.in_({'🧠','❓'}), RecipeFlow.waiting_for_dish_idea)
async def handle_cornercases1(message: Message):
    await message.answer("You cant use this command here")


@dp.message(F.text.in_({'🧠','❓'}), RecipeFlow.reading_faq)
async def handle_cornercases2(message: Message):
    await message.answer("You cant use this command here")


async def send_to_main_menu(message, chat_id:int, full_name:str, state: FSMContext, bot: Bot):
    text = t("main_menu_text",(await state.get_data()).get("lang", "en"),full_name = html.bold(html.quote(full_name)))
    menu_message = await bot.send_message(text=text,chat_id=chat_id,reply_markup=MAIN_MENU_KEYBOARD)
    await state.clear()
    await state.update_data(menu_message_id = menu_message.message_id)
    await state.update_data(lang = await dbget_user_language(user_id=message.from_user.id))
    print(await dbget_user_language(user_id=message.from_user.id))


async def ask_for_language(full_name: str, state: FSMContext, bot: Bot, user_id: int, chat_id: int):
    text = f"Hello! {full_name}\n Select your language:\n1.English\n2.Polski\n3.Русский"

    await state.set_state(RecipeFlow.selecting_language)
    await dbadd_user(user_id=user_id)

    await bot.send_message(text=text,chat_id=chat_id,reply_markup=LANGUAGE_KEYBOARD)





async def main() -> None:
    bot = Bot(token=TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))

    await dp.start_polling(bot)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, stream=sys.stdout)
    asyncio.run(main())



