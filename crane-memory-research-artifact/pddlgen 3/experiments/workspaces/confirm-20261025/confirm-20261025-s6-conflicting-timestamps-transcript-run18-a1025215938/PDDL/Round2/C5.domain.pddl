(define (domain blocksworld-crane-c5)
  (:requirements :strips :typing :negative-preconditions)
  (:types crane block table - object)
  (:predicates
    (clear ?x - object)
    (flagged ?x - object)
    (handempty ?c - object)
    (heavy ?x - object)
    (heavy-capable ?c - object)
    (marked ?x - object)
    (on ?x - object ?y - object)
    (ontable ?x - object ?t - object)
    (sealed ?x - object)
    (table-full ?t - object)
    (holding ?c - object ?b - object)
  )

  (:action pick-up-table-light
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (handempty ?c) (clear ?b) (ontable ?b ?t) (not (heavy ?b)) (not (flagged ?t)))
    :effect (and (holding ?c ?b) (not (handempty ?c)) (not (clear ?b)) (not (ontable ?b ?t)) (not (table-full ?t)))
  )

  (:action pick-up-table-heavy
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (handempty ?c) (clear ?b) (ontable ?b ?t) (heavy ?b) (heavy-capable ?c) (not (flagged ?t)))
    :effect (and (holding ?c ?b) (not (handempty ?c)) (not (clear ?b)) (not (ontable ?b ?t)) (not (table-full ?t)))
  )

  (:action unstack-light
    :parameters (?c - crane ?b - block ?under - block)
    :precondition (and (handempty ?c) (clear ?b) (on ?b ?under) (not (heavy ?b)))
    :effect (and (holding ?c ?b) (clear ?under) (not (handempty ?c)) (not (clear ?b)) (not (on ?b ?under)))
  )

  (:action unstack-heavy
    :parameters (?c - crane ?b - block ?under - block)
    :precondition (and (handempty ?c) (clear ?b) (on ?b ?under) (heavy ?b) (heavy-capable ?c))
    :effect (and (holding ?c ?b) (clear ?under) (not (handempty ?c)) (not (clear ?b)) (not (on ?b ?under)))
  )

  (:action put-on-table
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (holding ?c ?b) (not (flagged ?t)) (not (table-full ?t)))
    :effect (and (handempty ?c) (clear ?b) (ontable ?b ?t) (table-full ?t) (not (holding ?c ?b)))
  )

  (:action stack-light
    :parameters (?c - crane ?b - block ?under - block)
    :precondition (and (holding ?c ?b) (clear ?under) (not (heavy ?b)) (not (marked ?under)))
    :effect (and (handempty ?c) (clear ?b) (on ?b ?under) (not (clear ?under)) (not (holding ?c ?b)))
  )

  (:action stack-heavy
    :parameters (?c - crane ?b - block ?under - block)
    :precondition (and (holding ?c ?b) (clear ?under) (heavy ?b) (heavy-capable ?c) (not (marked ?under)))
    :effect (and (handempty ?c) (clear ?b) (on ?b ?under) (not (clear ?under)) (not (holding ?c ?b)))
  )
)
