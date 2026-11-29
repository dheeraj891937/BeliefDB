(define (domain blocksworld-crane-c6)
  (:requirements :strips :typing :negative-preconditions)
  (:types block table crane - object)
  (:predicates
    (clear ?x - object)
    (flagged ?x - object)
    (handempty ?x - object)
    (heavy ?x - object)
    (heavy-capable ?x - object)
    (marked ?x - object)
    (on ?x1 - object ?x2 - object)
    (ontable ?x1 - object ?x2 - object)
    (sealed ?x1 - object)
    (table-full ?x1 - object)
    (holding ?c - object ?b - object)
  )

  (:action move-table-to-table
    :parameters (?c - crane ?b - block ?from - table ?to - table)
    :precondition (and (handempty ?c) (clear ?b) (ontable ?b ?from) (not (flagged ?from)) (not (flagged ?to)) (not (table-full ?to))
                       (or (not (heavy ?b)) (heavy-capable ?c)))
    :effect (and (not (ontable ?b ?from)) (ontable ?b ?to) (not (table-full ?from)))
  )

  (:action pickup-from-table
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (handempty ?c) (clear ?b) (ontable ?b ?t) (not (flagged ?t))
                       (or (not (heavy ?b)) (heavy-capable ?c)))
    :effect (and (not (handempty ?c)) (not (ontable ?b ?t)) (not (clear ?b)) (holding ?c ?b) (not (table-full ?t)))
  )

  (:action putdown-on-table
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (holding ?c ?b) (not (flagged ?t)) (not (table-full ?t)))
    :effect (and (handempty ?c) (not (holding ?c ?b)) (ontable ?b ?t) (clear ?b))
  )

  (:action stack
    :parameters (?c - crane ?b1 - block ?b2 - block)
    :precondition (and (holding ?c ?b1) (clear ?b2) (not (sealed ?b1)))
    :effect (and (handempty ?c) (not (holding ?c ?b1)) (on ?b1 ?b2) (not (clear ?b2)) (clear ?b1))
  )

  (:action unstack
    :parameters (?c - crane ?b1 - block ?b2 - block)
    :precondition (and (handempty ?c) (clear ?b1) (on ?b1 ?b2)
                       (or (not (heavy ?b1)) (heavy-capable ?c)))
    :effect (and (not (handempty ?c)) (holding ?c ?b1) (not (on ?b1 ?b2)) (clear ?b2) (not (clear ?b1)))
  )
)
